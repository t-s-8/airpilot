"""Typed data contracts for AirPilot backend, events, settings, and API."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AppMode(StrEnum):
    PRESENTER = "presenter"
    DESKTOP = "desktop"


class ControlMode(StrEnum):
    SIMULATION = "simulation"
    LIVE = "live"


class SourceKind(StrEnum):
    CAMERA = "camera"
    REPLAY = "replay"
    SYNTHETIC = "synthetic"


class CameraState(StrEnum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    PERMISSION_DENIED = "permission_denied"
    BUSY = "busy"
    DISCONNECTED = "disconnected"
    MISSING_MODEL = "missing_model"
    ERROR = "error"


class SessionState(StrEnum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


class VisualState(StrEnum):
    """Nine distinct product UI states."""

    LOADING = "loading"
    CAMERA_BLOCKED = "camera_blocked"
    NO_HAND = "no_hand"
    PAUSED = "paused"
    ARMED = "armed"
    SIMULATION = "simulation"
    LIVE = "live"
    RECONNECTING = "reconnecting"
    ERROR = "error"


class GestureKind(StrEnum):
    NONE = "none"
    POINT = "point"
    PINCH = "pinch"
    OPEN_PALM = "open_palm"
    CLOSED_FIST = "closed_fist"
    TWO_FINGER = "two_finger"
    SWIPE_LEFT = "swipe_left"
    SWIPE_RIGHT = "swipe_right"


class FSMState(StrEnum):
    DISARMED = "disarmed"
    IDLE = "idle"
    POINTING = "pointing"
    PINCH_HELD = "pinch_held"
    SCROLLING = "scrolling"
    COOLDOWN = "cooldown"


class ActionKind(StrEnum):
    NONE = "none"
    POINTER_MOVE = "pointer_move"
    PREVIOUS_SLIDE = "previous_slide"
    NEXT_SLIDE = "next_slide"
    CLICK = "click"
    SCROLL = "scroll"
    PULSE = "pulse"


class AdapterStatus(StrEnum):
    OK = "ok"
    SIMULATED = "simulated"
    PERMISSION_DENIED = "permission_denied"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class LandmarkPoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    x: float
    y: float
    z: float = 0.0


class LandmarkFrame(BaseModel):
    """Unified output emitted by camera, replay, and synthetic sources."""

    model_config = ConfigDict(frozen=True)

    timestamp_ms: int
    source: SourceKind
    hand_detected: bool
    landmarks: list[LandmarkPoint] = Field(default_factory=list)
    handedness: str | None = None
    fps: float = 0.0
    inference_ms: float = 0.0
    frame_width: int = 640
    frame_height: int = 480


class CalibrationZone(BaseModel):
    """Normalized active tracking region inside the mirrored frame [0, 1]."""

    x_min: float = Field(default=0.18, ge=0.0, le=0.45)
    y_min: float = Field(default=0.18, ge=0.0, le=0.45)
    x_max: float = Field(default=0.82, ge=0.55, le=1.0)
    y_max: float = Field(default=0.82, ge=0.55, le=1.0)

    @field_validator("x_max")
    @classmethod
    def check_x_span(cls, value: float, info: Any) -> float:
        x_min = info.data.get("x_min", 0.18)
        if value - x_min < 0.2:
            raise ValueError("Calibration width must be at least 20% of the frame.")
        return value

    @field_validator("y_max")
    @classmethod
    def check_y_span(cls, value: float, info: Any) -> float:
        y_min = info.data.get("y_min", 0.18)
        if value - y_min < 0.2:
            raise ValueError("Calibration height must be at least 20% of the frame.")
        return value


class EnabledActions(BaseModel):
    pointer_move: bool = True
    previous_slide: bool = True
    next_slide: bool = True
    click: bool = True
    scroll: bool = True
    pulse: bool = True


class AirPilotSettings(BaseModel):
    """Validated user settings persisted locally outside the repository."""

    app_mode: AppMode = AppMode.PRESENTER
    control_mode: ControlMode = ControlMode.SIMULATION
    source: SourceKind = SourceKind.CAMERA
    cursor_sensitivity: float = Field(default=1.15, ge=0.4, le=2.5)
    smoothing_min_cutoff: float = Field(default=1.35, ge=0.3, le=5.0)
    smoothing_beta: float = Field(default=0.08, ge=0.0, le=1.0)
    scroll_sensitivity: float = Field(default=1.0, ge=0.25, le=3.0)
    cooldown_ms: int = Field(default=750, ge=250, le=2000)
    calibration: CalibrationZone = Field(default_factory=CalibrationZone)
    enabled_actions: EnabledActions = Field(default_factory=EnabledActions)
    show_landmarks: bool = True
    show_calibration_zone: bool = True


class SettingsPatch(BaseModel):
    """Partial settings update accepted from the frontend."""

    app_mode: AppMode | None = None
    control_mode: ControlMode | None = None
    source: SourceKind | None = None
    cursor_sensitivity: float | None = Field(default=None, ge=0.4, le=2.5)
    smoothing_min_cutoff: float | None = Field(default=None, ge=0.3, le=5.0)
    smoothing_beta: float | None = Field(default=None, ge=0.0, le=1.0)
    scroll_sensitivity: float | None = Field(default=None, ge=0.25, le=3.0)
    cooldown_ms: int | None = Field(default=None, ge=250, le=2000)
    calibration: CalibrationZone | None = None
    enabled_actions: EnabledActions | None = None
    show_landmarks: bool | None = None
    show_calibration_zone: bool | None = None


class FingerStates(BaseModel):
    thumb: bool = False
    index: bool = False
    middle: bool = False
    ring: bool = False
    pinky: bool = False


class GestureFeatures(BaseModel):
    """Normalized, palm-size-invariant geometric features for one frame."""

    palm_size: float = 0.0
    pinch_ratio: float = 1.0
    palm_center_x: float = 0.5
    palm_center_y: float = 0.5
    index_tip_x: float = 0.5
    index_tip_y: float = 0.5
    fingers: FingerStates = Field(default_factory=FingerStates)


class GestureIntent(BaseModel):
    """Output emitted by GestureStateMachine for one frame."""

    fsm_state: FSMState
    gesture: GestureKind
    action: ActionKind = ActionKind.NONE
    pointer_x: float | None = None
    pointer_y: float | None = None
    scroll_delta: float = 0.0
    cooldown_remaining_ms: int = 0
    reason: str = ""


class AdapterResult(BaseModel):
    status: AdapterStatus
    action: ActionKind
    message: str


class PermissionStatus(BaseModel):
    camera: Literal["unknown", "granted", "denied"] = "unknown"
    accessibility: Literal["unknown", "granted", "denied"] = "unknown"
    responsible_process: str = "Unknown"


class EngineSnapshot(BaseModel):
    """Complete state summary sent on WebSocket connect and status updates."""

    commit: str
    app_mode: AppMode
    control_mode: ControlMode
    source: SourceKind
    camera_state: CameraState
    session_state: SessionState
    visual_state: VisualState
    fsm_state: FSMState
    gesture: GestureKind
    hand_detected: bool
    fps: float
    inference_ms: float
    latency_ms: float
    cooldown_remaining_ms: int
    permissions: PermissionStatus
    camera_message: str
    error_message: str | None = None
    error_action_pane: Literal["camera", "accessibility", None] = None
    settings: AirPilotSettings
    static_dir: str = ""
    replay_name: str = ""
    synthetic_scenario: str = "presenter_cycle"


class EventEnvelope(BaseModel):
    """Versioned typed event envelope sent over WebSocket."""

    version: Literal[1] = 1
    type: Literal[
        "connection_status",
        "camera_status",
        "tracking_status",
        "landmark_frame",
        "gesture_detected",
        "action_executed",
        "session_state",
        "settings_updated",
        "error",
    ]
    timestamp_ms: int
    payload: dict[str, Any]


class ClientCommand(BaseModel):
    """Strictly validated command sent from frontend to backend over WebSocket."""

    model_config = ConfigDict(extra="forbid")

    command: Literal[
        "start_camera",
        "stop_camera",
        "start_session",
        "pause_session",
        "resume_session",
        "stop_session",
        "emergency_pause",
        "set_source",
        "set_synthetic_scenario",
        "update_settings",
        "open_permission_pane",
        "request_snapshot",
    ]
    params: dict[str, Any] = Field(default_factory=dict)


class ActionEventRecord(BaseModel):
    """In-memory event record rendered in the lower event strip (metadata only)."""

    timestamp_ms: int
    gesture: GestureKind
    action: ActionKind
    status: AdapterStatus
    message: str
    source: SourceKind
