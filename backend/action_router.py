"""Routes validated gesture intents to enabled actions safely."""

from __future__ import annotations

from backend.models import (
    ActionKind,
    AdapterResult,
    AdapterStatus,
    AirPilotSettings,
    AppMode,
    ControlMode,
    GestureIntent,
)
from backend.system_adapters import (
    KEY_LEFT_ARROW,
    KEY_RIGHT_ARROW,
    SystemActionAdapter,
)

ACTION_LABELS: dict[ActionKind, str] = {
    ActionKind.NONE: "No action",
    ActionKind.POINTER_MOVE: "Pointer",
    ActionKind.PREVIOUS_SLIDE: "Previous slide",
    ActionKind.NEXT_SLIDE: "Next slide",
    ActionKind.CLICK: "Click",
    ActionKind.SCROLL: "Scroll",
    ActionKind.PULSE: "Highlight",
}


class ActionRouter:
    """Single choke point enforcing Simulation Mode, arming, and per-action enables."""

    def __init__(self, adapter: SystemActionAdapter) -> None:
        self._adapter = adapter

    def _is_enabled(self, action: ActionKind, settings: AirPilotSettings) -> bool:
        en = settings.enabled_actions
        mapping = {
            ActionKind.POINTER_MOVE: en.pointer_move,
            ActionKind.PREVIOUS_SLIDE: en.previous_slide,
            ActionKind.NEXT_SLIDE: en.next_slide,
            ActionKind.CLICK: en.click,
            ActionKind.SCROLL: en.scroll,
            ActionKind.PULSE: en.pulse,
        }
        return mapping.get(action, False)

    def route(
        self,
        intent: GestureIntent,
        settings: AirPilotSettings,
        *,
        armed: bool,
    ) -> AdapterResult | None:
        """Execute or simulate the gesture intent.

        Guarantees no system API is ever invoked unless armed=True,
        control_mode=LIVE, and the specific action is enabled.
        """
        action = intent.action
        if action == ActionKind.NONE:
            return None
        if not armed:
            return None
        if not self._is_enabled(action, settings):
            return None

        # On-screen presenter pointer and pulse are purely in-app visual feedback.
        if action == ActionKind.PULSE:
            return AdapterResult(
                status=AdapterStatus.SIMULATED
                if settings.control_mode == ControlMode.SIMULATION
                else AdapterStatus.OK,
                action=action,
                message="Highlight pulse.",
            )
        if action == ActionKind.POINTER_MOVE and settings.app_mode == AppMode.PRESENTER:
            return AdapterResult(
                status=AdapterStatus.SIMULATED
                if settings.control_mode == ControlMode.SIMULATION
                else AdapterStatus.OK,
                action=action,
                message="Presenter pointer updated.",
            )

        # Simulation Mode never calls the OS adapter.
        if settings.control_mode != ControlMode.LIVE:
            return AdapterResult(
                status=AdapterStatus.SIMULATED,
                action=action,
                message=f"Simulated {ACTION_LABELS.get(action, 'action').lower()}.",
            )

        if action == ActionKind.PREVIOUS_SLIDE:
            return self._adapter.press_key(KEY_LEFT_ARROW, action)
        if action == ActionKind.NEXT_SLIDE:
            return self._adapter.press_key(KEY_RIGHT_ARROW, action)
        if action == ActionKind.CLICK:
            return self._adapter.left_click()
        if action == ActionKind.SCROLL:
            return self._adapter.scroll(intent.scroll_delta)
        if action == ActionKind.POINTER_MOVE:
            if intent.pointer_x is None or intent.pointer_y is None:
                return None
            return self._adapter.move_cursor(intent.pointer_x, intent.pointer_y)

        return None
