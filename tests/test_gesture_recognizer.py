"""Unit tests for One Euro Filter, static classifiers, hysteresis, and swipes."""

from __future__ import annotations

from backend.gesture_features import extract_features
from backend.gesture_recognizer import (
    GestureRecognizer,
    OneEuroFilter2D,
    classify_static_pose,
)
from backend.landmark_source import build_hand_pose
from backend.models import GestureKind


def test_static_classification_for_all_poses() -> None:
    assert classify_static_pose(extract_features(build_hand_pose("point"))) == GestureKind.POINT
    assert classify_static_pose(extract_features(build_hand_pose("pinch", pinch_distance_ratio=0.18))) == GestureKind.PINCH
    assert classify_static_pose(extract_features(build_hand_pose("two_finger"))) == GestureKind.TWO_FINGER
    assert classify_static_pose(extract_features(build_hand_pose("open_palm"))) == GestureKind.OPEN_PALM
    assert classify_static_pose(extract_features(build_hand_pose("closed_fist"))) == GestureKind.CLOSED_FIST


def test_single_frame_glitch_does_not_trigger_gesture() -> None:
    rec = GestureRecognizer()
    pinch = extract_features(build_hand_pose("pinch", pinch_distance_ratio=0.15))
    assert rec.update(pinch, 0) == GestureKind.NONE
    assert rec.update(pinch, 40) == GestureKind.NONE
    # Third consecutive frame stabilizes pinch
    assert rec.update(pinch, 80) == GestureKind.PINCH


def test_pinch_hysteresis_ignores_mid_band_jitter() -> None:
    rec = GestureRecognizer()
    tight = extract_features(build_hand_pose("pinch", pinch_distance_ratio=0.15))
    for i in range(3):
        rec.update(tight, i * 40)
    # Oscillating between 0.36 and 0.41 (inside hysteresis band 0.34..0.44) must hold pinch
    for i in range(10):
        ratio = 0.36 if i % 2 == 0 else 0.41
        jitter = extract_features(build_hand_pose("pinch", pinch_distance_ratio=ratio))
        assert rec.update(jitter, 120 + i * 40) == GestureKind.PINCH
    # Clear release above 0.44 for 2 frames drops pinch
    released = extract_features(build_hand_pose("pinch", pinch_distance_ratio=0.60))
    assert rec.update(released, 600) == GestureKind.PINCH
    assert rec.update(released, 640) != GestureKind.PINCH


def test_horizontal_swipe_right_and_buffer_clear() -> None:
    rec = GestureRecognizer()
    detected: list[GestureKind] = []
    for i in range(10):
        cx = 0.30 + i * 0.045
        feats = extract_features(build_hand_pose("open_palm", cx=cx, cy=0.55))
        detected.append(rec.update(feats, i * 35))
    assert detected.count(GestureKind.SWIPE_RIGHT) == 1


def test_horizontal_swipe_left() -> None:
    rec = GestureRecognizer()
    detected: list[GestureKind] = []
    for i in range(10):
        cx = 0.72 - i * 0.045
        feats = extract_features(build_hand_pose("open_palm", cx=cx, cy=0.55))
        detected.append(rec.update(feats, i * 35))
    assert detected.count(GestureKind.SWIPE_LEFT) == 1


def test_vertical_movement_does_not_trigger_horizontal_swipe() -> None:
    rec = GestureRecognizer()
    for i in range(10):
        cy = 0.30 + i * 0.045
        feats = extract_features(build_hand_pose("open_palm", cx=0.50, cy=cy))
        assert rec.update(feats, i * 35) not in (GestureKind.SWIPE_LEFT, GestureKind.SWIPE_RIGHT)


def test_one_euro_filter_dampens_jitter_and_resets() -> None:
    flt = OneEuroFilter2D(min_cutoff=1.0, beta=0.05)
    raw_xs = [0.50 + (0.02 if i % 2 == 0 else -0.02) for i in range(20)]
    smoothed = [flt.filter(x, 0.5, i * 33)[0] for i, x in enumerate(raw_xs)]
    # Tail variance should be clearly smaller than raw oscillation amplitude.
    tail_spread = max(smoothed[-6:]) - min(smoothed[-6:])
    assert tail_spread < 0.025
    # Reset should snap immediately to new coordinates without carrying old state.
    flt.reset()
    nx, ny = flt.filter(0.10, 0.90, 2000)
    assert nx == 0.10
    assert ny == 0.90
