"""Unit tests for GestureStateMachine safety invariants and transitions."""

from __future__ import annotations

from backend.gesture_features import extract_features
from backend.gesture_state_machine import GestureStateMachine, map_calibrated_pointer
from backend.landmark_source import build_hand_pose
from backend.models import (
    ActionKind,
    AirPilotSettings,
    AppMode,
    CalibrationZone,
    FSMState,
    GestureFeatures,
    GestureKind,
)


def test_disarmed_emits_no_actions() -> None:
    fsm = GestureStateMachine()
    feats = extract_features(build_hand_pose("point"))
    intent = fsm.step(
        armed=False,
        hand_detected=True,
        gesture=GestureKind.POINT,
        features=feats,
        timestamp_ms=100,
        settings=AirPilotSettings(),
    )
    assert intent.fsm_state == FSMState.DISARMED
    assert intent.action == ActionKind.NONE


def test_pinch_emits_exactly_one_click_while_held_and_freezes_pointer() -> None:
    fsm = GestureStateMachine()
    settings = AirPilotSettings(app_mode=AppMode.DESKTOP, cooldown_ms=600)
    pinch_feats = extract_features(build_hand_pose("pinch", pinch_distance_ratio=0.16))

    first = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.PINCH,
        features=pinch_feats,
        timestamp_ms=1000,
        settings=settings,
    )
    assert first.action == ActionKind.CLICK
    assert first.fsm_state == FSMState.PINCH_HELD
    assert first.pointer_x is None

    # Hold pinch beyond cooldown duration: still MUST NOT click again or move pointer
    for dt in (1050, 1200, 1650, 2200):
        held = fsm.step(
            armed=True,
            hand_detected=True,
            gesture=GestureKind.PINCH,
            features=pinch_feats,
            timestamp_ms=dt,
            settings=settings,
        )
        assert held.action == ActionKind.NONE
        assert held.fsm_state == FSMState.PINCH_HELD
        assert held.pointer_x is None


def test_swipe_enters_cooldown_and_blocks_second_action_in_same_window() -> None:
    fsm = GestureStateMachine()
    settings = AirPilotSettings(app_mode=AppMode.PRESENTER, cooldown_ms=750)
    feats = extract_features(build_hand_pose("open_palm"))

    first = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.SWIPE_RIGHT,
        features=feats,
        timestamp_ms=1000,
        settings=settings,
    )
    assert first.action == ActionKind.NEXT_SLIDE
    assert first.fsm_state == FSMState.COOLDOWN

    # Immediate second swipe or pinch inside cooldown window must emit nothing.
    blocked_swipe = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.SWIPE_LEFT,
        features=feats,
        timestamp_ms=1300,
        settings=settings,
    )
    blocked_pinch = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.PINCH,
        features=feats,
        timestamp_ms=1500,
        settings=settings,
    )
    assert blocked_swipe.action == ActionKind.NONE
    assert blocked_pinch.action == ActionKind.NONE

    # After cooldown expires, action works again.
    after = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.SWIPE_LEFT,
        features=feats,
        timestamp_ms=1800,
        settings=settings,
    )
    assert after.action == ActionKind.PREVIOUS_SLIDE


def test_open_palm_and_closed_fist_are_neutral() -> None:
    fsm = GestureStateMachine()
    settings = AirPilotSettings(app_mode=AppMode.PRESENTER)
    for gesture in (GestureKind.OPEN_PALM, GestureKind.CLOSED_FIST):
        intent = fsm.step(
            armed=True,
            hand_detected=True,
            gesture=gesture,
            features=GestureFeatures(),
            timestamp_ms=500,
            settings=settings,
        )
        assert intent.action == ActionKind.NONE
        assert intent.fsm_state == FSMState.IDLE


def test_no_hand_never_moves_pointer() -> None:
    fsm = GestureStateMachine()
    settings = AirPilotSettings(app_mode=AppMode.DESKTOP)
    intent = fsm.step(
        armed=True,
        hand_detected=False,
        gesture=GestureKind.POINT,
        features=GestureFeatures(),
        timestamp_ms=900,
        settings=settings,
    )
    assert intent.action == ActionKind.NONE
    assert intent.pointer_x is None
    assert intent.pointer_y is None


def test_two_finger_scroll_sets_anchor_and_emits_delta_in_desktop_mode() -> None:
    fsm = GestureStateMachine()
    settings = AirPilotSettings(app_mode=AppMode.DESKTOP, scroll_sensitivity=1.0)
    base = extract_features(build_hand_pose("two_finger", cy=0.50))
    moved_up = extract_features(build_hand_pose("two_finger", cy=0.42))

    anchor = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.TWO_FINGER,
        features=base,
        timestamp_ms=100,
        settings=settings,
    )
    assert anchor.fsm_state == FSMState.SCROLLING
    assert anchor.action == ActionKind.NONE

    scrolled = fsm.step(
        armed=True,
        hand_detected=True,
        gesture=GestureKind.TWO_FINGER,
        features=moved_up,
        timestamp_ms=150,
        settings=settings,
    )
    assert scrolled.action == ActionKind.SCROLL
    assert scrolled.scroll_delta > 0


def test_map_calibrated_pointer_clamps_bounds() -> None:
    import pytest

    zone = CalibrationZone(x_min=0.2, y_min=0.2, x_max=0.8, y_max=0.8)
    px, py = map_calibrated_pointer(0.5, 0.5, zone, sensitivity=1.0)
    assert px == pytest.approx(0.5, abs=1e-9)
    assert py == pytest.approx(0.5, abs=1e-9)
    assert map_calibrated_pointer(0.0, 0.0, zone, sensitivity=1.0) == (0.0, 0.0)
    assert map_calibrated_pointer(1.0, 1.0, zone, sensitivity=1.0) == (1.0, 1.0)
