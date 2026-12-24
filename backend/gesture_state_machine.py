"""Explicit finite state machine for safe, conflict-free gesture actions."""

from __future__ import annotations

from backend.gesture_recognizer import OneEuroFilter2D
from backend.models import (
    ActionKind,
    AirPilotSettings,
    AppMode,
    CalibrationZone,
    FSMState,
    GestureFeatures,
    GestureIntent,
    GestureKind,
)

HAND_ABSENT_RESET_MS = 250


def map_calibrated_pointer(
    raw_x: float,
    raw_y: float,
    zone: CalibrationZone,
    sensitivity: float,
) -> tuple[float, float]:
    """Map mirrored fingertip coords inside the calibration zone to [0, 1]."""
    span_x = max(zone.x_max - zone.x_min, 0.2)
    span_y = max(zone.y_max - zone.y_min, 0.2)
    norm_x = (raw_x - zone.x_min) / span_x
    norm_y = (raw_y - zone.y_min) / span_y
    # Apply sensitivity around center so neutral hand posture stays centered.
    scaled_x = 0.5 + (norm_x - 0.5) * sensitivity
    scaled_y = 0.5 + (norm_y - 0.5) * sensitivity
    return max(0.0, min(1.0, scaled_x)), max(0.0, min(1.0, scaled_y))


class GestureStateMachine:
    """Enforces arming, cooldowns, press/release click edges, and single-action windows."""

    def __init__(self) -> None:
        self._state: FSMState = FSMState.DISARMED
        self._cooldown_until_ms: int = 0
        self._last_hand_ms: int | None = None
        self._scroll_anchor_y: float | None = None
        self._filter = OneEuroFilter2D()

    @property
    def state(self) -> FSMState:
        return self._state

    def reset(self, armed: bool = False) -> None:
        self._state = FSMState.IDLE if armed else FSMState.DISARMED
        self._cooldown_until_ms = 0
        self._last_hand_ms = None
        self._scroll_anchor_y = None
        self._filter.reset()

    def _cooldown_remaining(self, timestamp_ms: int) -> int:
        return max(0, self._cooldown_until_ms - timestamp_ms)

    def step(
        self,
        *,
        armed: bool,
        hand_detected: bool,
        gesture: GestureKind,
        features: GestureFeatures,
        timestamp_ms: int,
        settings: AirPilotSettings,
    ) -> GestureIntent:
        """Advance the state machine for one frame and emit at most one intent."""
        self._filter.configure(
            min_cutoff=settings.smoothing_min_cutoff,
            beta=settings.smoothing_beta,
        )

        if not armed:
            self._scroll_anchor_y = None
            self._filter.reset()
            self._state = FSMState.DISARMED
            return GestureIntent(
                fsm_state=self._state,
                gesture=GestureKind.NONE,
                action=ActionKind.NONE,
                reason="Session paused or idle.",
            )

        if self._state == FSMState.DISARMED:
            self._state = FSMState.IDLE

        if not hand_detected:
            self._scroll_anchor_y = None
            self._filter.reset()
            if (
                self._last_hand_ms is None
                or timestamp_ms - self._last_hand_ms >= HAND_ABSENT_RESET_MS
            ) and (self._state != FSMState.COOLDOWN or self._cooldown_remaining(timestamp_ms) == 0):
                self._state = FSMState.IDLE
            return GestureIntent(
                fsm_state=self._state,
                gesture=GestureKind.NONE,
                action=ActionKind.NONE,
                cooldown_remaining_ms=self._cooldown_remaining(timestamp_ms),
                reason="No hand in frame.",
            )

        self._last_hand_ms = timestamp_ms

        # Hold lock MUST run before generic cooldown check so a long held pinch
        # never drops to COOLDOWN -> IDLE -> double-click.
        if self._state == FSMState.PINCH_HELD:
            if gesture == GestureKind.PINCH:
                return GestureIntent(
                    fsm_state=FSMState.PINCH_HELD,
                    gesture=GestureKind.PINCH,
                    action=ActionKind.NONE,
                    reason="Pinch held; awaiting release.",
                )
            # Released pinch -> brief post-release cooldown prevents bounce clicks.
            self._cooldown_until_ms = timestamp_ms + max(200, settings.cooldown_ms // 3)
            self._state = FSMState.COOLDOWN
            self._filter.reset()
            return GestureIntent(
                fsm_state=FSMState.COOLDOWN,
                gesture=gesture,
                action=ActionKind.NONE,
                cooldown_remaining_ms=self._cooldown_remaining(timestamp_ms),
                reason="Pinch released; settling.",
            )

        # Active cooldown blocks new discrete actions and suppresses pointer drift.
        remaining_cd = self._cooldown_remaining(timestamp_ms)
        if remaining_cd > 0:
            self._state = FSMState.COOLDOWN
            return GestureIntent(
                fsm_state=self._state,
                gesture=gesture,
                action=ActionKind.NONE,
                cooldown_remaining_ms=remaining_cd,
                reason="Cooldown active.",
            )
        if self._state == FSMState.COOLDOWN:
            self._state = FSMState.IDLE

        # Swipes: single discrete trigger + immediate cooldown.
        if gesture in (GestureKind.SWIPE_LEFT, GestureKind.SWIPE_RIGHT):
            self._scroll_anchor_y = None
            self._filter.reset()
            self._cooldown_until_ms = timestamp_ms + settings.cooldown_ms
            self._state = FSMState.COOLDOWN
            if settings.app_mode == AppMode.PRESENTER:
                action = (
                    ActionKind.PREVIOUS_SLIDE
                    if gesture == GestureKind.SWIPE_LEFT
                    else ActionKind.NEXT_SLIDE
                )
                return GestureIntent(
                    fsm_state=self._state,
                    gesture=gesture,
                    action=action,
                    cooldown_remaining_ms=settings.cooldown_ms,
                    reason="Slide navigation triggered.",
                )
            return GestureIntent(
                fsm_state=self._state,
                gesture=gesture,
                action=ActionKind.NONE,
                cooldown_remaining_ms=settings.cooldown_ms,
                reason="Swipe ignored in Desktop Mode.",
            )

        # Pinch rising edge: exactly one click (Desktop) or pulse (Presenter).
        if gesture == GestureKind.PINCH:
            self._scroll_anchor_y = None
            self._state = FSMState.PINCH_HELD
            self._cooldown_until_ms = timestamp_ms + max(250, settings.cooldown_ms // 2)
            action = (
                ActionKind.CLICK if settings.app_mode == AppMode.DESKTOP else ActionKind.PULSE
            )
            return GestureIntent(
                fsm_state=self._state,
                gesture=GestureKind.PINCH,
                action=action,
                cooldown_remaining_ms=self._cooldown_remaining(timestamp_ms),
                reason="Pinch press edge.",
            )

        # Two-finger pose: vertical scroll in Desktop Mode, neutral in Presenter Mode.
        if gesture == GestureKind.TWO_FINGER and settings.app_mode == AppMode.DESKTOP:
            self._state = FSMState.SCROLLING
            if self._scroll_anchor_y is None:
                self._scroll_anchor_y = features.palm_center_y
                return GestureIntent(
                    fsm_state=self._state,
                    gesture=gesture,
                    action=ActionKind.NONE,
                    reason="Scroll anchor set.",
                )
            raw_dy = features.palm_center_y - self._scroll_anchor_y
            # Deadzone avoids micro-jitter scrolling while fingers hold steady.
            if abs(raw_dy) < 0.015:
                return GestureIntent(
                    fsm_state=self._state,
                    gesture=gesture,
                    action=ActionKind.NONE,
                    reason="Within scroll deadzone.",
                )
            self._scroll_anchor_y = features.palm_center_y
            scroll_delta = -raw_dy * 42.0 * settings.scroll_sensitivity
            return GestureIntent(
                fsm_state=self._state,
                gesture=gesture,
                action=ActionKind.SCROLL,
                scroll_delta=scroll_delta,
                reason="Vertical scroll.",
            )

        self._scroll_anchor_y = None

        # Pointing: smooth calibrated pointer movement.
        if gesture == GestureKind.POINT:
            self._state = FSMState.POINTING
            mapped_x, mapped_y = map_calibrated_pointer(
                features.index_tip_x,
                features.index_tip_y,
                settings.calibration,
                settings.cursor_sensitivity,
            )
            sx, sy = self._filter.filter(mapped_x, mapped_y, timestamp_ms)
            return GestureIntent(
                fsm_state=self._state,
                gesture=GestureKind.POINT,
                action=ActionKind.POINTER_MOVE,
                pointer_x=sx,
                pointer_y=sy,
                reason="Pointer tracking.",
            )

        # Open palm, closed fist, or unrecognized pose -> neutral idle.
        self._state = FSMState.IDLE
        self._filter.reset()
        return GestureIntent(
            fsm_state=self._state,
            gesture=gesture,
            action=ActionKind.NONE,
            reason="Neutral posture.",
        )
