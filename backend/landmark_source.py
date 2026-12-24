"""Unified LandmarkSource protocol with camera, replay, and synthetic sources.

Allows every gesture rule, state transition, action route, and UI screen to run
deterministically with zero camera permissions and zero webcam hardware.
"""

from __future__ import annotations

import json
import math
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from backend.config import DEFAULT_REPLAY_PATH
from backend.logging_config import get_logger
from backend.models import LandmarkFrame, LandmarkPoint, SourceKind

logger = get_logger("source")


def build_hand_pose(
    pose: str,
    *,
    cx: float = 0.5,
    cy: float = 0.55,
    scale: float = 0.16,
    pinch_distance_ratio: float | None = None,
    tip_offset_x: float = 0.0,
    tip_offset_y: float = 0.0,
) -> list[LandmarkPoint]:
    """Generate anatomically consistent 21-landmark hand poses for tests & synthetic mode.

    Coordinates are in mirrored normalized [0, 1] display space.
    """
    wrist = (cx, cy + scale * 1.1)

    def _finger(base_x: float, base_y: float, extended: bool, dx: float = 0.0) -> list[tuple[float, float]]:
        mcp = (base_x, base_y)
        if extended:
            pip = (base_x + dx * 0.35, base_y - scale * 0.55)
            dip = (base_x + dx * 0.70, base_y - scale * 0.95)
            tip = (base_x + dx, base_y - scale * 1.32)
        else:
            pip = (base_x + dx * 0.2, base_y - scale * 0.28)
            dip = (base_x + dx * 0.1, base_y - scale * 0.05)
            tip = (base_x, base_y + scale * 0.18)
        return [mcp, pip, dip, tip]

    if pose == "point" or pose == "pinch":
        ext = (False, True, False, False, False)
    elif pose == "two_finger":
        ext = (False, True, True, False, False)
    elif pose == "open_palm":
        ext = (True, True, True, True, True)
    elif pose == "closed_fist":
        ext = (False, False, False, False, False)
    else:
        ext = (True, True, True, True, True)

    thumb_ext, idx_ext, mid_ext, rng_ext, pnk_ext = ext

    index_pts = _finger(cx - scale * 0.34, cy + scale * 0.15, idx_ext, dx=-scale * 0.06)
    middle_pts = _finger(cx - scale * 0.08, cy + scale * 0.10, mid_ext, dx=-scale * 0.01)
    ring_pts = _finger(cx + scale * 0.18, cy + scale * 0.16, rng_ext, dx=scale * 0.04)
    pinky_pts = _finger(cx + scale * 0.42, cy + scale * 0.28, pnk_ext, dx=scale * 0.10)

    if idx_ext and pose in ("point", "two_finger"):
        # Apply controllable fingertip offset for smooth pointer trajectory tests.
        ix, iy = index_pts[3]
        index_pts[3] = (ix + tip_offset_x, iy + tip_offset_y)

    # Thumb landmarks
    cmc = (cx - scale * 0.45, cy + scale * 0.72)
    t_mcp = (cx - scale * 0.62, cy + scale * 0.44)
    if thumb_ext:
        t_ip = (cx - scale * 0.80, cy + scale * 0.16)
        t_tip = (cx - scale * 0.96, cy - scale * 0.08)
    else:
        t_ip = (cx - scale * 0.40, cy + scale * 0.28)
        t_tip = (cx - scale * 0.22, cy + scale * 0.22)

    if pose == "pinch" or pinch_distance_ratio is not None:
        ratio = 0.18 if pinch_distance_ratio is None else pinch_distance_ratio
        ix, iy = index_pts[3]
        palm_len = math.hypot(wrist[0] - middle_pts[0][0], wrist[1] - middle_pts[0][1])
        gap = max(0.0, ratio) * palm_len
        t_tip = (ix - gap * 0.7, iy + gap * 0.7)
        t_ip = ((t_mcp[0] + t_tip[0]) * 0.5, (t_mcp[1] + t_tip[1]) * 0.5)

    all_pts = [
        wrist,
        cmc,
        t_mcp,
        t_ip,
        t_tip,
        *index_pts,
        *middle_pts,
        *ring_pts,
        *pinky_pts,
    ]
    return [LandmarkPoint(x=round(x, 5), y=round(y, 5), z=0.0) for x, y in all_pts]


class LandmarkSource(Protocol):
    """Unified source contract consumed by AirPilotEngine."""

    kind: SourceKind

    def start(self, on_frame: Callable[[LandmarkFrame], None]) -> bool: ...
    def stop(self) -> None: ...


class SyntheticSource:
    """Scripted deterministic landmark stream requiring zero camera or permissions."""

    kind = SourceKind.SYNTHETIC

    def __init__(self, scenario: str = "presenter_cycle", fps: float = 24.0) -> None:
        self.scenario = scenario
        self.fps = fps
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def set_scenario(self, scenario: str) -> None:
        self.scenario = scenario

    def _frame_for_tick(self, tick: int, ts_ms: int) -> LandmarkFrame:
        t = (tick % 168)  # 7-second loop at 24 fps
        sc = self.scenario

        if sc == "no_hand":
            return LandmarkFrame(
                timestamp_ms=ts_ms,
                source=SourceKind.SYNTHETIC,
                hand_detected=False,
                fps=self.fps,
            )

        if sc == "desktop_cycle":
            if t < 60:
                ang = (t / 60.0) * 2.0 * math.pi
                cx = 0.5 + 0.14 * math.cos(ang)
                cy = 0.58 + 0.08 * math.sin(ang)
                lms = build_hand_pose("point", cx=cx, cy=cy)
            elif t < 84:
                lms = build_hand_pose("pinch", cx=0.52, cy=0.55, pinch_distance_ratio=0.16)
            elif t < 100:
                lms = build_hand_pose("open_palm", cx=0.52, cy=0.55)
            elif t < 148:
                dy = 0.10 * math.sin(((t - 100) / 48.0) * 2.0 * math.pi)
                lms = build_hand_pose("two_finger", cx=0.5, cy=0.55 + dy)
            else:
                lms = build_hand_pose("closed_fist", cx=0.5, cy=0.55)
            return LandmarkFrame(
                timestamp_ms=ts_ms,
                source=SourceKind.SYNTHETIC,
                hand_detected=True,
                landmarks=lms,
                handedness="Right",
                fps=self.fps,
            )

        if sc == "jittery_pinch":
            # Oscillates around the enter/exit band (0.36..0.42) to demonstrate hysteresis.
            ratio = 0.16 if t < 20 else (0.39 if t % 2 == 0 else 0.36) if t < 60 else 0.65
            lms = build_hand_pose("pinch", cx=0.5, cy=0.55, pinch_distance_ratio=ratio)
            return LandmarkFrame(
                timestamp_ms=ts_ms,
                source=SourceKind.SYNTHETIC,
                hand_detected=True,
                landmarks=lms,
                handedness="Right",
                fps=self.fps,
            )

        # Default: presenter_cycle (smooth transitions: point -> hold -> swipe right -> hold -> swipe left -> pinch -> fist -> no hand)
        if t < 40:
            ang = (t / 40.0) * 2.0 * math.pi
            lms = build_hand_pose(
                "point",
                cx=0.48 + 0.08 * math.cos(ang),
                cy=0.55 + 0.06 * math.sin(ang),
            )
        elif t < 56:
            # Brief neutral pause at left before sweeping right (no teleport jump).
            prog = (t - 40) / 15.0
            lms = build_hand_pose("open_palm", cx=0.56 - 0.24 * prog, cy=0.55)
        elif t < 74:
            # Hold steady on left so the prep move settles out of swipe window.
            lms = build_hand_pose("open_palm", cx=0.32, cy=0.55)
        elif t < 84:
            prog = (t - 74) / 9.0
            lms = build_hand_pose("open_palm", cx=0.32 + 0.36 * prog, cy=0.55)
        elif t < 104:
            lms = build_hand_pose("open_palm", cx=0.68, cy=0.55)
        elif t < 114:
            prog = (t - 104) / 9.0
            lms = build_hand_pose("open_palm", cx=0.68 - 0.36 * prog, cy=0.55)
        elif t < 126:
            lms = build_hand_pose("open_palm", cx=0.42, cy=0.55)
        elif t < 144:
            lms = build_hand_pose("pinch", cx=0.50, cy=0.55, pinch_distance_ratio=0.16)
        elif t < 156:
            lms = build_hand_pose("closed_fist", cx=0.50, cy=0.55)
        else:
            return LandmarkFrame(
                timestamp_ms=ts_ms,
                source=SourceKind.SYNTHETIC,
                hand_detected=False,
                fps=self.fps,
            )

        return LandmarkFrame(
            timestamp_ms=ts_ms,
            source=SourceKind.SYNTHETIC,
            hand_detected=True,
            landmarks=lms,
            handedness="Right",
            fps=self.fps,
        )

    def start(self, on_frame: Callable[[LandmarkFrame], None]) -> bool:
        self.stop()
        self._stop.clear()
        interval = 1.0 / max(self.fps, 1.0)

        def _loop() -> None:
            tick = 0
            while not self._stop.is_set():
                t0 = time.monotonic()
                frame = self._frame_for_tick(tick, int(t0 * 1000))
                on_frame(frame)
                tick += 1
                remaining = interval - (time.monotonic() - t0)
                if remaining > 0:
                    self._stop.wait(timeout=remaining)

        self._thread = threading.Thread(target=_loop, name="airpilot-synthetic", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None


class ReplaySource:
    """Replays recorded landmark sequences from JSON at a fixed frame rate."""

    kind = SourceKind.REPLAY

    def __init__(self, path: Path | None = None, loop: bool = True) -> None:
        self.path = path or DEFAULT_REPLAY_PATH
        self.loop = loop
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.replay_name: str = self.path.stem
        self._fps: float = 24.0
        self._frames: list[dict] = []

    def _load(self) -> None:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.replay_name = str(raw.get("name", self.path.stem))
        self._fps = float(raw.get("fps", 24.0))
        self._frames = list(raw.get("frames", []))

    def start(self, on_frame: Callable[[LandmarkFrame], None]) -> bool:
        self.stop()
        try:
            self._load()
        except Exception as exc:
            logger.warning(f"Failed to load replay fixture ({type(exc).__name__})")
            return False
        if not self._frames:
            return False

        self._stop.clear()
        interval = 1.0 / max(self._fps, 1.0)

        def _loop() -> None:
            idx = 0
            while not self._stop.is_set():
                t0 = time.monotonic()
                item = self._frames[idx]
                lms = [
                    LandmarkPoint(x=float(p["x"]), y=float(p["y"]), z=float(p.get("z", 0.0)))
                    for p in item.get("landmarks", [])
                ]
                frame = LandmarkFrame(
                    timestamp_ms=int(t0 * 1000),
                    source=SourceKind.REPLAY,
                    hand_detected=bool(item.get("hand_detected", len(lms) == 21)),
                    landmarks=lms,
                    handedness=item.get("handedness"),
                    fps=self._fps,
                )
                on_frame(frame)
                idx += 1
                if idx >= len(self._frames):
                    if not self.loop:
                        break
                    idx = 0
                remaining = interval - (time.monotonic() - t0)
                if remaining > 0:
                    self._stop.wait(timeout=remaining)

        self._thread = threading.Thread(target=_loop, name="airpilot-replay", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None
