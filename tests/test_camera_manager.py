"""Tests for CameraManager lifecycle and error states using fake captures."""

from __future__ import annotations

import threading
import time

import numpy as np

from backend.camera_manager import CameraManager
from backend.models import CameraState


class FakeCapture:
    def __init__(self, opened: bool = True, fail_reads: bool = False) -> None:
        self._opened = opened
        self._fail_reads = fail_reads
        self.released = False

    def isOpened(self) -> bool:
        return self._opened

    def read(self):
        if self._fail_reads:
            return False, None
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        frame[:, 120:, 2] = 255  # bright bar on right side to verify horizontal mirror
        time.sleep(0.01)
        return True, frame

    def set(self, _prop_id: int, _value: float) -> bool:
        return True

    def get(self, _prop_id: int) -> float:
        return 0.0

    def release(self) -> None:
        self.released = True


def test_permission_denied_state_never_opens_camera() -> None:
    called = False

    def factory(_idx: int):
        nonlocal called
        called = True
        return FakeCapture()

    mgr = CameraManager(capture_factory=factory, permission_checker=lambda: "denied")
    assert mgr.start() is False
    assert mgr.state == CameraState.PERMISSION_DENIED
    assert called is False


def test_busy_camera_state_releases_capture() -> None:
    cap = FakeCapture(opened=False)
    mgr = CameraManager(capture_factory=lambda _i: cap, permission_checker=lambda: "granted")
    assert mgr.start() is False
    assert mgr.state == CameraState.BUSY
    assert cap.released is True


def test_camera_disconnect_transitions_safely() -> None:
    cap = FakeCapture(opened=True, fail_reads=True)
    disconnected = threading.Event()

    def on_state(st: CameraState, _msg: str) -> None:
        if st == CameraState.DISCONNECTED:
            disconnected.set()

    mgr = CameraManager(
        capture_factory=lambda _i: cap,
        permission_checker=lambda: "granted",
        on_state=on_state,
    )
    assert mgr.start() is True
    assert disconnected.wait(timeout=2.0)
    assert mgr.state == CameraState.DISCONNECTED
    assert cap.released is True


def test_camera_mirrors_frames_and_stops_within_two_seconds() -> None:
    cap = FakeCapture(opened=True)
    got_rgb = threading.Event()
    left_pixel_r: list[int] = []

    def on_frame(rgb: np.ndarray, _ts: int, _w: int, _h: int) -> None:
        # Original BGR had red bar on right (x>=120); mirrored RGB must have red on left (x<40).
        left_pixel_r.append(int(rgb[60, 10, 0]))
        got_rgb.set()

    mgr = CameraManager(
        capture_factory=lambda _i: cap,
        jpeg_encoder=lambda _f, _q: b"fakejpeg",
        permission_checker=lambda: "granted",
        on_frame=on_frame,
    )
    assert mgr.start() is True
    assert got_rgb.wait(timeout=2.0)
    assert left_pixel_r[0] == 255

    t0 = time.monotonic()
    mgr.stop()
    assert time.monotonic() - t0 < 2.0
    assert mgr.state == CameraState.STOPPED
    assert cap.released is True
    jpeg, _ = mgr.get_latest_jpeg(0, timeout_s=0.05)
    assert jpeg is None
