"""Camera capture manager with distinct error states and MJPEG preview buffer."""

from __future__ import annotations

import contextlib
import platform
import threading
import time
from collections.abc import Callable
from typing import Any, Protocol

import numpy as np

from backend.logging_config import get_logger
from backend.models import CameraState

logger = get_logger("camera")

CAMERA_MESSAGES: dict[CameraState, str] = {
    CameraState.STOPPED: "Camera is stopped.",
    CameraState.STARTING: "Starting camera…",
    CameraState.RUNNING: "Camera is active.",
    CameraState.PERMISSION_DENIED: (
        "Camera access is blocked. Allow Camera access in System Settings and try again."
    ),
    CameraState.BUSY: "Camera is in use by another app. Close that app and try again.",
    CameraState.DISCONNECTED: "Camera disconnected. Reconnect it and start again.",
    CameraState.MISSING_MODEL: (
        "Tracking model is missing. Run the model setup command and start again."
    ),
    CameraState.ERROR: "Camera could not start. Check that a camera is available and retry.",
}


class VideoCaptureProtocol(Protocol):
    """Minimal capture interface enabling deterministic unit tests with fakes."""

    def isOpened(self) -> bool: ...
    def read(self) -> tuple[bool, Any]: ...
    def set(self, prop_id: int, value: float) -> bool: ...
    def get(self, prop_id: int) -> float: ...
    def release(self) -> None: ...


def check_macos_camera_authorization() -> str:
    """Return 'granted', 'denied', or 'unknown' without triggering a system dialog."""
    if platform.system() != "Darwin":
        return "unknown"
    try:
        import AVFoundation

        status = AVFoundation.AVCaptureDevice.authorizationStatusForMediaType_(
            AVFoundation.AVMediaTypeVideo
        )
        # 3=authorized, 2=denied, 1=restricted, 0=notDetermined
        if status == 3:
            return "granted"
        if status in (1, 2):
            return "denied"
        return "unknown"
    except Exception:
        return "unknown"


def _default_capture_factory(device_index: int) -> VideoCaptureProtocol:
    import cv2

    backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
    cap = cv2.VideoCapture(device_index, backend)
    return cap


def _default_encode_jpeg(bgr_frame: np.ndarray, quality: int = 72) -> bytes | None:
    import cv2

    ok, buf = cv2.imencode(".jpg", bgr_frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        return None
    return bytes(buf.tobytes())


class CameraManager:
    """Owns camera lifecycle, mirrored preview JPEG buffer, and clean shutdown (< 2s)."""

    def __init__(
        self,
        device_index: int = 0,
        target_width: int = 640,
        target_height: int = 480,
        capture_factory: Callable[[int], VideoCaptureProtocol] | None = None,
        jpeg_encoder: Callable[[np.ndarray, int], bytes | None] | None = None,
        permission_checker: Callable[[], str] | None = None,
        on_frame: Callable[[np.ndarray, int, int, int], None] | None = None,
        on_state: Callable[[CameraState, str], None] | None = None,
    ) -> None:
        self.device_index = device_index
        self.target_width = target_width
        self.target_height = target_height
        self._capture_factory = capture_factory or _default_capture_factory
        self._jpeg_encoder = jpeg_encoder or _default_encode_jpeg
        self._permission_checker = permission_checker or check_macos_camera_authorization
        self._on_frame = on_frame
        self._on_state = on_state

        self._lock = threading.Lock()
        self._frame_cond = threading.Condition(self._lock)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._cap: VideoCaptureProtocol | None = None

        self._state: CameraState = CameraState.STOPPED
        self._message: str = CAMERA_MESSAGES[CameraState.STOPPED]
        self._latest_jpeg: bytes | None = None
        self._jpeg_seq: int = 0
        self._fps: float = 0.0
        self._frame_count: int = 0
        self._fps_window_start: float = 0.0

    @property
    def state(self) -> CameraState:
        with self._lock:
            return self._state

    @property
    def message(self) -> str:
        with self._lock:
            return self._message

    @property
    def fps(self) -> float:
        with self._lock:
            return self._fps

    def set_state(self, state: CameraState, message: str | None = None) -> None:
        msg = message or CAMERA_MESSAGES[state]
        with self._lock:
            self._state = state
            self._message = msg
            if state != CameraState.RUNNING:
                self._latest_jpeg = None
                self._fps = 0.0
                self._frame_cond.notify_all()
        if self._on_state is not None:
            self._on_state(state, msg)

    def get_latest_jpeg(self, last_seq: int, timeout_s: float = 0.5) -> tuple[bytes | None, int]:
        """Block briefly until a newer JPEG frame is available or camera stops."""
        with self._frame_cond:
            if self._jpeg_seq == last_seq and self._state == CameraState.RUNNING:
                self._frame_cond.wait(timeout=timeout_s)
            if self._state != CameraState.RUNNING or self._latest_jpeg is None:
                return None, self._jpeg_seq
            return self._latest_jpeg, self._jpeg_seq

    def clear_preview(self) -> None:
        with self._frame_cond:
            self._latest_jpeg = None
            self._jpeg_seq += 1
            self._frame_cond.notify_all()

    def start(self) -> bool:
        """Start camera capture on a background thread. Returns False on immediate failure."""
        self.stop()
        self.set_state(CameraState.STARTING)

        perm = self._permission_checker()
        if perm == "denied":
            self.set_state(CameraState.PERMISSION_DENIED)
            return False

        try:
            cap = self._capture_factory(self.device_index)
        except Exception as exc:
            logger.warning(f"Camera factory failed ({type(exc).__name__})")
            err_text = str(exc).lower()
            if "busy" in err_text or "in use" in err_text:
                self.set_state(CameraState.BUSY)
            elif "denied" in err_text or "permission" in err_text or "not authorized" in err_text:
                self.set_state(CameraState.PERMISSION_DENIED)
            else:
                self.set_state(CameraState.ERROR)
            return False

        if not cap.isOpened():
            with contextlib.suppress(Exception):
                cap.release()
            post_perm = self._permission_checker()
            if post_perm == "denied":
                self.set_state(CameraState.PERMISSION_DENIED)
            else:
                self.set_state(CameraState.BUSY)
            return False

        # Request 640x480 for reliable Apple Silicon throughput and low latency.
        cap.set(3, float(self.target_width))   # CAP_PROP_FRAME_WIDTH
        cap.set(4, float(self.target_height))  # CAP_PROP_FRAME_HEIGHT
        cap.set(5, 30.0)                       # CAP_PROP_FPS

        self._stop_event.clear()
        self._cap = cap
        self._fps_window_start = time.monotonic()
        self._frame_count = 0
        self.set_state(CameraState.RUNNING)

        self._thread = threading.Thread(
            target=self._capture_loop,
            name="airpilot-camera",
            daemon=True,
        )
        self._thread.start()
        return True

    def _capture_loop(self) -> None:
        consecutive_failures = 0
        while not self._stop_event.is_set():
            cap = self._cap
            if cap is None:
                break
            ok, frame = cap.read()
            if not ok or frame is None:
                consecutive_failures += 1
                if consecutive_failures >= 15:
                    logger.warning("Camera stream stopped returning frames.")
                    self.set_state(CameraState.DISCONNECTED)
                    break
                time.sleep(0.02)
                continue

            consecutive_failures = 0
            # Mirror horizontally so overlay coordinates match user's left/right naturally.
            mirrored = np.ascontiguousarray(frame[:, ::-1, :])
            h, w = int(mirrored.shape[0]), int(mirrored.shape[1])
            now_ms = int(time.monotonic() * 1000)

            jpeg = self._jpeg_encoder(mirrored, 72)
            with self._frame_cond:
                self._frame_count += 1
                elapsed = time.monotonic() - self._fps_window_start
                if elapsed >= 0.5:
                    self._fps = round(self._frame_count / elapsed, 1)
                    self._frame_count = 0
                    self._fps_window_start = time.monotonic()
                if jpeg is not None:
                    self._latest_jpeg = jpeg
                    self._jpeg_seq += 1
                    self._frame_cond.notify_all()

            if self._on_frame is not None:
                # Convert BGR -> RGB for MediaPipe without copying twice unnecessarily.
                rgb = np.ascontiguousarray(mirrored[:, :, ::-1])
                self._on_frame(rgb, now_ms, w, h)

        self._release_capture()

    def _release_capture(self) -> None:
        with self._lock:
            cap = self._cap
            self._cap = None
        if cap is not None:
            try:
                cap.release()
            except Exception as exc:
                logger.warning(f"Error releasing camera ({type(exc).__name__})")

    def stop(self) -> None:
        """Stop capture thread and release camera hardware within 2 seconds."""
        self._stop_event.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.5)
        self._release_capture()
        self.clear_preview()
        if self.state in (CameraState.RUNNING, CameraState.STARTING):
            self.set_state(CameraState.STOPPED)
