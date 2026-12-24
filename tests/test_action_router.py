"""Tests proving ActionRouter safety gates with a spy adapter."""

from __future__ import annotations

from backend.action_router import ActionRouter
from backend.models import (
    ActionKind,
    AdapterStatus,
    AirPilotSettings,
    AppMode,
    ControlMode,
    EnabledActions,
    FSMState,
    GestureIntent,
    GestureKind,
)
from tests.conftest import SpyAdapter


def test_simulation_mode_never_calls_system_adapter(spy_adapter: SpyAdapter) -> None:
    router = ActionRouter(spy_adapter)
    settings = AirPilotSettings(app_mode=AppMode.DESKTOP, control_mode=ControlMode.SIMULATION)

    intents = [
        GestureIntent(fsm_state=FSMState.POINTING, gesture=GestureKind.POINT, action=ActionKind.POINTER_MOVE, pointer_x=0.5, pointer_y=0.5),
        GestureIntent(fsm_state=FSMState.PINCH_HELD, gesture=GestureKind.PINCH, action=ActionKind.CLICK),
        GestureIntent(fsm_state=FSMState.SCROLLING, gesture=GestureKind.TWO_FINGER, action=ActionKind.SCROLL, scroll_delta=3.0),
        GestureIntent(fsm_state=FSMState.COOLDOWN, gesture=GestureKind.SWIPE_RIGHT, action=ActionKind.NEXT_SLIDE),
    ]
    for intent in intents:
        res = router.route(intent, settings, armed=True)
        assert res is not None
        assert res.status == AdapterStatus.SIMULATED
    assert spy_adapter.calls == []


def test_disarmed_session_never_calls_system_adapter(spy_adapter: SpyAdapter) -> None:
    router = ActionRouter(spy_adapter)
    settings = AirPilotSettings(app_mode=AppMode.DESKTOP, control_mode=ControlMode.LIVE)
    intent = GestureIntent(fsm_state=FSMState.PINCH_HELD, gesture=GestureKind.PINCH, action=ActionKind.CLICK)
    assert router.route(intent, settings, armed=False) is None
    assert spy_adapter.calls == []


def test_disabled_action_never_calls_system_adapter(spy_adapter: SpyAdapter) -> None:
    router = ActionRouter(spy_adapter)
    settings = AirPilotSettings(
        app_mode=AppMode.PRESENTER,
        control_mode=ControlMode.LIVE,
        enabled_actions=EnabledActions(next_slide=False),
    )
    intent = GestureIntent(fsm_state=FSMState.COOLDOWN, gesture=GestureKind.SWIPE_RIGHT, action=ActionKind.NEXT_SLIDE)
    assert router.route(intent, settings, armed=True) is None
    assert spy_adapter.calls == []


def test_live_enabled_presenter_and_desktop_actions_call_adapter(spy_adapter: SpyAdapter) -> None:
    router = ActionRouter(spy_adapter)
    presenter = AirPilotSettings(app_mode=AppMode.PRESENTER, control_mode=ControlMode.LIVE)
    res_next = router.route(
        GestureIntent(fsm_state=FSMState.COOLDOWN, gesture=GestureKind.SWIPE_RIGHT, action=ActionKind.NEXT_SLIDE),
        presenter,
        armed=True,
    )
    assert res_next is not None and res_next.status == AdapterStatus.OK

    desktop = AirPilotSettings(app_mode=AppMode.DESKTOP, control_mode=ControlMode.LIVE)
    res_click = router.route(
        GestureIntent(fsm_state=FSMState.PINCH_HELD, gesture=GestureKind.PINCH, action=ActionKind.CLICK),
        desktop,
        armed=True,
    )
    assert res_click is not None and res_click.status == AdapterStatus.OK
    assert [name for name, _ in spy_adapter.calls] == ["press_key", "left_click"]
