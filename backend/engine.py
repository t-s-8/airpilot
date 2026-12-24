"""Central AirPilot engine coordinating source, tracker, gesture FSM, and actions."""

from __future__ import annotations

import platform
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any

from backend.action_router import ActionRouter
from backend.camera_manager import CAMERA_MESSAGES, CameraManager, check_macos_camera_authorization
from backend.config import FRONTEND_DIST_DIR, resolve_build_commit
from backend.gesture_features import extract_features
from backend.gesture_recognizer import GestureRecognizer
from backend.gesture_state_machine import GestureStateMachine
from backend.hand_tracker import HandTracker, ModelMissingError
from backend.landmark_source import ReplaySource, SyntheticSource
from backend.logging_config import get_logger
from backend.models import (
    ActionEventRecord,
    ActionKind,
    AdapterStatus,
    AirPilotSettings,
    CameraState,
    ControlMode,
    EngineSnapshot,
    GestureKind,
    LandmarkFrame,
    LandmarkPoint,
    PermissionStatus,
    SessionState,
    SettingsPatch,
    SourceKind,
    VisualState,
)
from backend.settings_service import SettingsService
from backend.system_adapters import (
    MacOSQuartzAdapter,
    SystemActionAdapter,
    open_system_settings_pane,
)

logger = get_logger("engine")

MAX_RECENT_EVENTS = 40


def _detect_responsible_process() -> str:
    import os

    term = os.environ.get("TERM_PROGRAM", "").strip()
    if term:
        return term
    if platform.system() == "Darwin":
        return "Current terminal or launcher app"
    return "Host application"


class AirPilotEngine:
    """Single source of truth for AirPilot state, tracking pipeline, and safety gates."""

    def __init__(
        self,
        settings_service: SettingsService | None = None,
        adapter: SystemActionAdapter | None = None,
        camera_manager: CameraManager | None = None,
        tracker: HandTracker | None = None,
        event_sink: Callable[[str, dict[str, Any]], None] | None = None,
        commit: str | None = None,
        static_dir: str | None = None,
    ) -> None:
        self.settings_service = settings_service or SettingsService()
        self.adapter: SystemActionAdapter = adapter or MacOSQuartzAdapter()
        self.router = ActionRouter(self.adapter)
        self.recognizer = GestureRecognizer()
        self.fsm = GestureStateMachine()
        self.commit = commit or resolve_build_commit()
        self.static_dir = static_dir or str(FRONTEND_DIST_DIR)
        self._event_sink = event_sink

        self._lock = threading.Lock()
        self._session_state: SessionState = SessionState.IDLE
        self._camera_state: CameraState = CameraState.STOPPED
        self._camera_message: str = CAMERA_MESSAGES[CameraState.STOPPED]
        self._error_message: str | None = None
        self._error_action_pane: str | None = None

        self._gesture: GestureKind = GestureKind.NONE
        self._hand_detected: bool = False
        self._fps: float = 0.0
        self._inference_ms: float = 0.0
        self._latency_ms: float = 0.0
        self._cooldown_remaining_ms: int = 0
        self._last_pointer: tuple[float, float] | None = None
        self._recent_events: deque[ActionEventRecord] = deque(maxlen=MAX_RECENT_EVENTS)
        self._last_landmark_emit_ms: int = 0
        self._last_pointer_emit_ms: int = 0
        self._last_scroll_log_ms: int = 0
        self._reconnecting: bool = False

        self.camera = camera_manager or CameraManager(
            on_frame=self._on_camera_rgb,
            on_state=self._on_camera_state,
        )
        self.tracker = tracker or HandTracker(on_result=self._on_tracker_result)
        self.replay = ReplaySource()
        self.synthetic = SyntheticSource()
        self._active_source_kind: SourceKind | None = None
        self._frame_dims: tuple[int, int] = (640, 480)
        self._last_submit_ms: int = 0

    def set_event_sink(self, sink: Callable[[str, dict[str, Any]], None]) -> None:
        self._event_sink = sink

    def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
        if self._event_sink is not None:
            self._event_sink(event_type, payload)

    @property
    def settings(self) -> AirPilotSettings:
        return self.settings_service.settings

    def permissions(self) -> PermissionStatus:
        cam = check_macos_camera_authorization()
        ax_ok = self.adapter.has_accessibility_permission()
        return PermissionStatus(
            camera=cam if cam in ("granted", "denied") else "unknown",  # type: ignore[arg-type]
            accessibility="granted" if ax_ok else "denied",
            responsible_process=_detect_responsible_process(),
        )

    def _compute_visual_state(self) -> VisualState:
        if self._reconnecting:
            return VisualState.RECONNECTING
        if self._camera_state in (CameraState.PERMISSION_DENIED, CameraState.MISSING_MODEL):
            return VisualState.CAMERA_BLOCKED
        if self._camera_state in (CameraState.BUSY, CameraState.DISCONNECTED, CameraState.ERROR):
            return VisualState.ERROR
        if self._camera_state == CameraState.STARTING:
            return VisualState.LOADING
        if self._session_state == SessionState.ERROR:
            return VisualState.ERROR
        if self._session_state == SessionState.PAUSED:
            return VisualState.PAUSED
        if self._session_state == SessionState.RUNNING:
            if not self._hand_detected:
                return VisualState.NO_HAND
            if self.settings.control_mode == ControlMode.LIVE:
                return VisualState.LIVE
            return VisualState.SIMULATION
        if self._camera_state == CameraState.RUNNING:
            return VisualState.ARMED if self._hand_detected else VisualState.NO_HAND
        return VisualState.PAUSED

    def snapshot(self) -> EngineSnapshot:
        with self._lock:
            return EngineSnapshot(
                commit=self.commit,
                app_mode=self.settings.app_mode,
                control_mode=self.settings.control_mode,
                source=self.settings.source,
                camera_state=self._camera_state,
                session_state=self._session_state,
                visual_state=self._compute_visual_state(),
                fsm_state=self.fsm.state,
                gesture=self._gesture,
                hand_detected=self._hand_detected,
                fps=self._fps,
                inference_ms=round(self._inference_ms, 1),
                latency_ms=round(self._latency_ms, 1),
                cooldown_remaining_ms=self._cooldown_remaining_ms,
                permissions=self.permissions(),
                camera_message=self._camera_message,
                error_message=self._error_message,
                error_action_pane=self._error_action_pane,  # type: ignore[arg-type]
                settings=self.settings,
                static_dir=self.static_dir,
                replay_name=self.replay.replay_name,
                synthetic_scenario=self.synthetic.scenario,
            )

    def recent_events(self) -> list[ActionEventRecord]:
        with self._lock:
            return list(self._recent_events)

    def _emit_status(self) -> None:
        self._emit("session_state", self.snapshot().model_dump(mode="json"))

    def _on_camera_state(self, state: CameraState, message: str) -> None:
        with self._lock:
            self._camera_state = state
            self._camera_message = message
            if state == CameraState.PERMISSION_DENIED:
                self._error_message = message
                self._error_action_pane = "camera"
                self._pause_for_safety_locked()
            elif state in (CameraState.BUSY, CameraState.DISCONNECTED, CameraState.ERROR) or state == CameraState.MISSING_MODEL:
                self._error_message = message
                self._error_action_pane = None
                self._pause_for_safety_locked()
            elif state == CameraState.RUNNING:
                self._error_message = None
                self._error_action_pane = None
        self._emit("camera_status", {"state": state.value, "message": message})
        self._emit_status()

    def _pause_for_safety_locked(self) -> None:
        if self._session_state == SessionState.RUNNING:
            self._session_state = SessionState.PAUSED
        self._hand_detected = False
        self._gesture = GestureKind.NONE
        self._cooldown_remaining_ms = 0
        self.recognizer.reset()
        self.fsm.reset(armed=False)

    def _on_camera_rgb(self, rgb_frame: Any, timestamp_ms: int, width: int, height: int) -> None:
        self._frame_dims = (width, height)
        self._last_submit_ms = timestamp_ms
        self.tracker.submit_rgb(rgb_frame, timestamp_ms)

    def _on_tracker_result(
        self,
        landmarks: list[LandmarkPoint],
        handedness: str | None,
        timestamp_ms: int,
        inference_ms: float,
    ) -> None:
        frame = LandmarkFrame(
            timestamp_ms=timestamp_ms,
            source=SourceKind.CAMERA,
            hand_detected=len(landmarks) == 21,
            landmarks=landmarks,
            handedness=handedness,
            fps=self.camera.fps,
            inference_ms=inference_ms,
            frame_width=self._frame_dims[0],
            frame_height=self._frame_dims[1],
        )
        self.process_frame(frame)

    def process_frame(self, frame: LandmarkFrame) -> None:
        """Process one LandmarkFrame from camera, replay, or synthetic source."""
        t_start = time.perf_counter()
        features = extract_features(frame.landmarks) if frame.hand_detected else None

        with self._lock:
            armed = self._session_state == SessionState.RUNNING
            prev_gesture = self._gesture
            prev_hand = self._hand_detected
            self._fps = frame.fps
            self._inference_ms = frame.inference_ms
            self._hand_detected = frame.hand_detected

            if features is not None:
                gesture = self.recognizer.update(features, frame.timestamp_ms)
            else:
                self.recognizer.reset()
                gesture = GestureKind.NONE

            from backend.models import GestureFeatures

            intent = self.fsm.step(
                armed=armed,
                hand_detected=frame.hand_detected,
                gesture=gesture,
                features=features or GestureFeatures(),
                timestamp_ms=frame.timestamp_ms,
                settings=self.settings,
            )
            self._gesture = intent.gesture
            self._cooldown_remaining_ms = intent.cooldown_remaining_ms
            self._last_pointer = (
                (intent.pointer_x, intent.pointer_y)
                if intent.pointer_x is not None and intent.pointer_y is not None
                else None
            )
            settings_copy = self.settings

        # Execute/simulate action outside the main state lock.
        result = self.router.route(intent, settings_copy, armed=armed)
        if result is not None and result.status == AdapterStatus.PERMISSION_DENIED:
            with self._lock:
                # Immediately disarm Live Control when Accessibility is refused.
                self.settings_service.apply_patch(SettingsPatch(control_mode=ControlMode.SIMULATION))
                self._error_message = result.message
                self._error_action_pane = "accessibility"
                self._pause_for_safety_locked()
            self._emit("error", {"message": result.message, "pane": "accessibility"})
            self._emit_status()

        proc_ms = (time.perf_counter() - t_start) * 1000.0
        with self._lock:
            self._latency_ms = frame.inference_ms + proc_ms

        now_ms = int(time.monotonic() * 1000)
        # Throttle landmark stream slightly (~30 Hz max) while keeping feedback instant.
        if now_ms - self._last_landmark_emit_ms >= 30:
            self._last_landmark_emit_ms = now_ms
            self._emit(
                "landmark_frame",
                {
                    "source": frame.source.value,
                    "hand_detected": frame.hand_detected,
                    "landmarks": [{"x": round(p.x, 4), "y": round(p.y, 4)} for p in frame.landmarks],
                    "pointer": (
                        {"x": round(intent.pointer_x, 4), "y": round(intent.pointer_y, 4)}
                        if intent.pointer_x is not None and intent.pointer_y is not None
                        else None
                    ),
                    "fingers": features.fingers.model_dump() if features is not None else None,
                    "pinch_ratio": round(features.pinch_ratio, 3) if features is not None else None,
                    "fps": frame.fps,
                    "inference_ms": round(frame.inference_ms, 1),
                    "latency_ms": round(self._latency_ms, 1),
                    "fsm_state": intent.fsm_state.value,
                    "gesture": intent.gesture.value,
                    "cooldown_remaining_ms": intent.cooldown_remaining_ms,
                },
            )

        if intent.gesture != prev_gesture or frame.hand_detected != prev_hand:
            self._emit(
                "gesture_detected",
                {
                    "gesture": intent.gesture.value,
                    "hand_detected": frame.hand_detected,
                    "fsm_state": intent.fsm_state.value,
                },
            )

        if result is not None and intent.action != ActionKind.NONE:
            # Don't flood the event strip with continuous pointer or scroll ticks.
            if intent.action == ActionKind.POINTER_MOVE:
                if now_ms - self._last_pointer_emit_ms < 250:
                    return
                self._last_pointer_emit_ms = now_ms
                return
            if intent.action == ActionKind.SCROLL:
                if now_ms - self._last_scroll_log_ms < 450:
                    return
                self._last_scroll_log_ms = now_ms
            rec = ActionEventRecord(
                timestamp_ms=int(time.time() * 1000),
                gesture=intent.gesture,
                action=intent.action,
                status=result.status,
                message=result.message,
                source=frame.source,
            )
            with self._lock:
                self._recent_events.appendleft(rec)
            self._emit("action_executed", rec.model_dump(mode="json"))

    def start_source(self) -> bool:
        """Start the currently configured landmark source."""
        self.stop_source()
        source_kind = self.settings.source
        self._active_source_kind = source_kind
        with self._lock:
            self._error_message = None
            self._error_action_pane = None

        if source_kind == SourceKind.REPLAY:
            ok = self.replay.start(self.process_frame)
            if ok:
                self._on_camera_state(CameraState.RUNNING, f"Replay active: {self.replay.replay_name}.")
            else:
                self._on_camera_state(CameraState.ERROR, "Replay fixture could not be loaded.")
            return ok

        if source_kind == SourceKind.SYNTHETIC:
            ok = self.synthetic.start(self.process_frame)
            if ok:
                self._on_camera_state(
                    CameraState.RUNNING, f"Synthetic input active: {self.synthetic.scenario}."
                )
            return ok

        # Real camera source: load model first so missing model is reported clearly.
        try:
            self.tracker.start()
        except ModelMissingError as exc:
            self._on_camera_state(CameraState.MISSING_MODEL, str(exc))
            return False
        except Exception:
            self._on_camera_state(CameraState.ERROR, "Hand tracker could not initialize.")
            return False

        ok = self.camera.start()
        if not ok:
            self.tracker.close()
            return False
        return True

    def stop_source(self) -> None:
        """Stop whichever landmark source is currently active and release resources."""
        self.replay.stop()
        self.synthetic.stop()
        self.camera.stop()
        self.tracker.close()
        self._active_source_kind = None
        with self._lock:
            self._camera_state = CameraState.STOPPED
            self._camera_message = CAMERA_MESSAGES[CameraState.STOPPED]
            self._hand_detected = False
            self._gesture = GestureKind.NONE
            self._fps = 0.0
            self._cooldown_remaining_ms = 0
            if self._session_state == SessionState.RUNNING:
                self._session_state = SessionState.PAUSED
            self.recognizer.reset()
            self.fsm.reset(armed=False)
        self._emit_status()

    def start_session(self) -> EngineSnapshot:
        """Start tracking session; starts active source if stopped."""
        if self._camera_state != CameraState.RUNNING and not self.start_source():
            return self.snapshot()
        with self._lock:
            self._session_state = SessionState.RUNNING
            self._error_message = None
            self._error_action_pane = None
            self.recognizer.reset()
            self.fsm.reset(armed=True)
        self._emit_status()
        return self.snapshot()

    def pause_session(self, reason: str | None = None) -> EngineSnapshot:
        with self._lock:
            self._pause_for_safety_locked()
            self._session_state = SessionState.PAUSED
            if reason:
                self._error_message = reason
        self._emit_status()
        return self.snapshot()

    def resume_session(self) -> EngineSnapshot:
        if self._camera_state != CameraState.RUNNING:
            return self.pause_session("Start the camera or select a replay source before resuming.")
        with self._lock:
            self._session_state = SessionState.RUNNING
            self._error_message = None
            self._error_action_pane = None
            self.recognizer.reset()
            self.fsm.reset(armed=True)
        self._emit_status()
        return self.snapshot()

    def stop_session(self) -> EngineSnapshot:
        self.stop_source()
        with self._lock:
            self._session_state = SessionState.IDLE
            self._error_message = None
            self._error_action_pane = None
        self._emit_status()
        return self.snapshot()

    def set_source(self, source: SourceKind) -> EngineSnapshot:
        was_running = self._camera_state == CameraState.RUNNING
        was_armed = self._session_state == SessionState.RUNNING
        self.stop_source()
        self.settings_service.apply_patch(SettingsPatch(source=source))
        if was_running:
            started = self.start_source()
            if started and was_armed:
                self.start_session()
        self._emit("settings_updated", self.settings.model_dump(mode="json"))
        self._emit_status()
        return self.snapshot()

    def set_synthetic_scenario(self, scenario: str) -> EngineSnapshot:
        allowed = {"presenter_cycle", "desktop_cycle", "jittery_pinch", "no_hand"}
        if scenario in allowed:
            self.synthetic.set_scenario(scenario)
            self.recognizer.reset()
            self.fsm.reset(armed=self._session_state == SessionState.RUNNING)
        self._emit_status()
        return self.snapshot()

    def update_settings(self, patch: SettingsPatch) -> EngineSnapshot:
        # Gate Live Control on real Accessibility permission.
        if patch.control_mode == ControlMode.LIVE and not self.adapter.has_accessibility_permission():
            msg = (
                "Live Control stays off until Accessibility access is granted in System Settings."
            )
            with self._lock:
                self._error_message = msg
                self._error_action_pane = "accessibility"
            self._emit("error", {"message": msg, "pane": "accessibility"})
            self._emit_status()
            return self.snapshot()

        updated = self.settings_service.apply_patch(patch)
        with self._lock:
            if patch.control_mode == ControlMode.SIMULATION and self._error_action_pane == "accessibility":
                self._error_message = None
                self._error_action_pane = None
        self._emit("settings_updated", updated.model_dump(mode="json"))
        self._emit_status()
        return self.snapshot()

    def handle_command(self, command: str, params: dict[str, Any]) -> EngineSnapshot:
        if command == "start_camera":
            self.start_source()
        elif command == "stop_camera":
            self.stop_source()
        elif command == "start_session":
            return self.start_session()
        elif command == "pause_session" or command == "emergency_pause":
            return self.pause_session()
        elif command == "resume_session":
            return self.resume_session()
        elif command == "stop_session":
            return self.stop_session()
        elif command == "set_source":
            raw_src = params.get("source", SourceKind.CAMERA.value)
            try:
                return self.set_source(SourceKind(raw_src))
            except ValueError:
                return self.snapshot()
        elif command == "set_synthetic_scenario":
            return self.set_synthetic_scenario(str(params.get("scenario", "presenter_cycle")))
        elif command == "update_settings":
            patch = SettingsPatch.model_validate(params)
            return self.update_settings(patch)
        elif command == "open_permission_pane":
            pane = str(params.get("pane", ""))
            open_system_settings_pane(pane)
        elif command == "request_snapshot":
            self._emit_status()
        return self.snapshot()

    def shutdown(self) -> None:
        """Stop all background threads and release camera/model handles."""
        self.stop_source()
        logger.info("AirPilot engine shut down cleanly.")
