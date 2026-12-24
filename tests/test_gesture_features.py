"""Unit tests for palm-size-normalized geometry and finger state features."""

from __future__ import annotations

import pytest

from backend.gesture_features import compute_palm_size, extract_features
from backend.landmark_source import build_hand_pose


def test_palm_size_scales_proportionally() -> None:
    small = build_hand_pose("open_palm", scale=0.10)
    large = build_hand_pose("open_palm", scale=0.22)
    assert compute_palm_size(large) > compute_palm_size(small) * 2.0


def test_extract_features_handles_empty_landmarks() -> None:
    feats = extract_features([])
    assert feats.palm_size == 0.0
    assert feats.pinch_ratio == 1.0
    assert not feats.fingers.index


def test_point_finger_states() -> None:
    feats = extract_features(build_hand_pose("point"))
    assert feats.fingers.index is True
    assert feats.fingers.middle is False
    assert feats.fingers.ring is False
    assert feats.fingers.pinky is False


def test_two_finger_states() -> None:
    feats = extract_features(build_hand_pose("two_finger"))
    assert feats.fingers.index is True
    assert feats.fingers.middle is True
    assert feats.fingers.ring is False
    assert feats.fingers.pinky is False


def test_open_palm_finger_states() -> None:
    feats = extract_features(build_hand_pose("open_palm"))
    assert feats.fingers.thumb is True
    assert feats.fingers.index is True
    assert feats.fingers.middle is True
    assert feats.fingers.ring is True
    assert feats.fingers.pinky is True


def test_closed_fist_finger_states() -> None:
    feats = extract_features(build_hand_pose("closed_fist"))
    assert feats.fingers.index is False
    assert feats.fingers.middle is False
    assert feats.fingers.ring is False
    assert feats.fingers.pinky is False


@pytest.mark.parametrize("scale", [0.10, 0.16, 0.25])
def test_pinch_ratio_is_invariant_to_hand_scale(scale: float) -> None:
    lms = build_hand_pose("pinch", scale=scale, pinch_distance_ratio=0.20)
    feats = extract_features(lms)
    assert feats.pinch_ratio == pytest.approx(0.20, abs=0.03)
