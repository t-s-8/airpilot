"""One Euro Filter smoothing, pure gesture classifiers, and temporal stability."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

from backend.models import GestureFeatures, GestureKind

# Palm-size-normalized pinch hysteresis thresholds
PINCH_ENTER_RATIO = 0.34
PINCH_EXIT_RATIO = 0.44

# Swipe stroke thresholds (palm-size normalized, in mirrored display space)
SWIPE_MIN_DISTANCE_RATIO = 0.70
SWIPE_MIN_DURATION_MS = 140
SWIPE_MAX_DURATION_MS = 620
SWIPE_DOMINANCE_RATIO = 1.6
SWIPE_LOCKOUT_MS = 650

# Consecutive-frame stability requirements per pose
STABILITY_FRAMES: dict[GestureKind, int] = {
    GestureKind.POINT: 3,
    GestureKind.PINCH: 3,
    GestureKind.TWO_FINGER: 4,
    GestureKind.OPEN_PALM: 4,
    GestureKind.CLOSED_FIST: 4,
}


class _LowPassFilter:
    def __init__(self) -> None:
        self._initialized = False
        self._value = 0.0

    def reset(self) -> None:
        self._initialized = False
        self._value = 0.0

    def filter(self, value: float, alpha: float) -> float:
        if not self._initialized:
            self._initialized = True
            self._value = value
            return value
        self._value = alpha * value + (1.0 - alpha) * self._value
        return self._value

    @property
    def last_value(self) -> float:
        return self._value


def _smoothing_factor(dt_s: float, cutoff_hz: float) -> float:
    r = 2.0 * math.pi * cutoff_hz * dt_s
    return r / (r + 1.0)


class OneEuroFilter2D:
    """Adaptive 2D One Euro Filter for low-jitter, low-lag pointer smoothing."""

    def __init__(
        self,
        min_cutoff: float = 1.35,
        beta: float = 0.08,
        d_cutoff: float = 1.0,
    ) -> None:
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self._last_ts_ms: int | None = None
        self._x = _LowPassFilter()
        self._y = _LowPassFilter()
        self._dx = _LowPassFilter()
        self._dy = _LowPassFilter()

    def configure(self, min_cutoff: float, beta: float) -> None:
        self.min_cutoff = max(0.1, min_cutoff)
        self.beta = max(0.0, beta)

    def reset(self) -> None:
        self._last_ts_ms = None
        self._x.reset()
        self._y.reset()
        self._dx.reset()
        self._dy.reset()

    def filter(self, x: float, y: float, timestamp_ms: int) -> tuple[float, float]:
        if self._last_ts_ms is None:
            self._last_ts_ms = timestamp_ms
            return self._x.filter(x, 1.0), self._y.filter(y, 1.0)

        dt_ms = max(timestamp_ms - self._last_ts_ms, 1)
        dt_s = min(dt_ms / 1000.0, 0.25)
        self._last_ts_ms = timestamp_ms

        a_d = _smoothing_factor(dt_s, self.d_cutoff)
        raw_dx = (x - self._x.last_value) / dt_s
        raw_dy = (y - self._y.last_value) / dt_s
        edx = self._dx.filter(raw_dx, a_d)
        edy = self._dy.filter(raw_dy, a_d)

        cutoff_x = self.min_cutoff + self.beta * abs(edx)
        cutoff_y = self.min_cutoff + self.beta * abs(edy)
        sx = self._x.filter(x, _smoothing_factor(dt_s, cutoff_x))
        sy = self._y.filter(y, _smoothing_factor(dt_s, cutoff_y))
        return sx, sy


def is_pinch(features: GestureFeatures, currently_pinched: bool) -> bool:
    """Pinch classifier with hysteresis to prevent threshold chatter."""
    threshold = PINCH_EXIT_RATIO if currently_pinched else PINCH_ENTER_RATIO
    return features.pinch_ratio < threshold


def is_point(features: GestureFeatures) -> bool:
    """Index extended, middle/ring/pinky curled."""
    f = features.fingers
    return f.index and not f.middle and not f.ring and not f.pinky


def is_two_finger(features: GestureFeatures) -> bool:
    """Index and middle extended, ring and pinky curled."""
    f = features.fingers
    return f.index and f.middle and not f.ring and not f.pinky


def is_open_palm(features: GestureFeatures) -> bool:
    """All four non-thumb fingers extended (neutral pose)."""
    f = features.fingers
    return f.index and f.middle and f.ring and f.pinky


def is_closed_fist(features: GestureFeatures) -> bool:
    """All four non-thumb fingers curled (neutral pose, never emergency stop)."""
    f = features.fingers
    return not f.index and not f.middle and not f.ring and not f.pinky


def classify_static_pose(
    features: GestureFeatures, currently_pinched: bool = False
) -> GestureKind:
    """Classify a single frame into one dominant static pose (priority order)."""
    # Closed fist pulls thumb and index close together; never misread it as a pinch.
    if is_closed_fist(features) and not currently_pinched:
        return GestureKind.CLOSED_FIST
    if is_pinch(features, currently_pinched=currently_pinched):
        return GestureKind.PINCH
    if is_point(features):
        return GestureKind.POINT
    if is_two_finger(features):
        return GestureKind.TWO_FINGER
    if is_open_palm(features):
        return GestureKind.OPEN_PALM
    return GestureKind.NONE


@dataclass(frozen=True)
class _PalmSample:
    timestamp_ms: int
    x: float
    y: float
    palm_size: float


class GestureRecognizer:
    """Combines static pose classification, temporal stability, and swipe detection."""

    def __init__(self) -> None:
        self._swipe_buffer: deque[_PalmSample] = deque(maxlen=40)
        self._candidate_pose: GestureKind = GestureKind.NONE
        self._candidate_count: int = 0
        self._stable_pose: GestureKind = GestureKind.NONE
        self._pinch_active: bool = False
        self._pinch_release_frames: int = 0
        self._swipe_lockout_until_ms: int = 0

    def reset(self) -> None:
        self._swipe_buffer.clear()
        self._candidate_pose = GestureKind.NONE
        self._candidate_count = 0
        self._stable_pose = GestureKind.NONE
        self._pinch_active = False
        self._pinch_release_frames = 0
        self._swipe_lockout_until_ms = 0

    def clear_swipe_buffer(self) -> None:
        self._swipe_buffer.clear()

    def _detect_swipe(self, now_ms: int) -> GestureKind | None:
        if len(self._swipe_buffer) < 3:
            return None
        newest = self._swipe_buffer[-1]
        for sample in self._swipe_buffer:
            dt = now_ms - sample.timestamp_ms
            if dt < SWIPE_MIN_DURATION_MS or dt > SWIPE_MAX_DURATION_MS:
                continue
            avg_palm = max((newest.palm_size + sample.palm_size) * 0.5, 1e-4)
            dx = newest.x - sample.x
            dy = newest.y - sample.y
            norm_dx = dx / avg_palm
            if abs(norm_dx) >= SWIPE_MIN_DISTANCE_RATIO and (
                abs(dx) >= abs(dy) * SWIPE_DOMINANCE_RATIO
            ):
                self._swipe_buffer.clear()
                return GestureKind.SWIPE_RIGHT if dx > 0 else GestureKind.SWIPE_LEFT
        return None

    def update(self, features: GestureFeatures, timestamp_ms: int) -> GestureKind:
        """Process one frame of normalized features and return stable gesture."""
        # Record palm trajectory and drop samples older than max swipe duration.
        self._swipe_buffer.append(
            _PalmSample(
                timestamp_ms=timestamp_ms,
                x=features.palm_center_x,
                y=features.palm_center_y,
                palm_size=features.palm_size,
            )
        )
        while (
            self._swipe_buffer
            and timestamp_ms - self._swipe_buffer[0].timestamp_ms > SWIPE_MAX_DURATION_MS
        ):
            self._swipe_buffer.popleft()

        # Check dynamic swipe only when not holding a pinch or two-finger scroll pose,
        # and outside post-swipe lockout.
        if (
            not self._pinch_active
            and self._stable_pose != GestureKind.TWO_FINGER
            and timestamp_ms >= self._swipe_lockout_until_ms
        ):
            swipe = self._detect_swipe(timestamp_ms)
            if swipe is not None:
                self._candidate_pose = GestureKind.NONE
                self._candidate_count = 0
                self._swipe_lockout_until_ms = timestamp_ms + SWIPE_LOCKOUT_MS
                return swipe

        raw_pose = classify_static_pose(features, currently_pinched=self._pinch_active)

        # Hysteresis release counter for pinch so noise never causes double-clicks.
        if self._pinch_active:
            if features.pinch_ratio > PINCH_EXIT_RATIO:
                self._pinch_release_frames += 1
                if self._pinch_release_frames >= 2:
                    self._pinch_active = False
                    self._pinch_release_frames = 0
                    self._stable_pose = GestureKind.NONE
                    self._candidate_pose = GestureKind.NONE
                    self._candidate_count = 0
                    return GestureKind.NONE
            else:
                self._pinch_release_frames = 0
            return GestureKind.PINCH

        if raw_pose == self._candidate_pose:
            self._candidate_count += 1
        else:
            self._candidate_pose = raw_pose
            self._candidate_count = 1

        required = STABILITY_FRAMES.get(raw_pose, 3)
        if raw_pose == GestureKind.NONE:
            if self._candidate_count >= 3:
                self._stable_pose = GestureKind.NONE
        elif self._candidate_count >= required:
            self._stable_pose = raw_pose
            if raw_pose == GestureKind.PINCH:
                self._pinch_active = True
                self._pinch_release_frames = 0
                self._swipe_buffer.clear()

        return self._stable_pose
