"""Unit tests for MacOSQuartzAdapter typed results and error paths."""

from __future__ import annotations

from backend.models import ActionKind, AdapterStatus
from backend.system_adapters import KEY_RIGHT_ARROW, MacOSQuartzAdapter


def test_adapter_reports_unavailable_when_quartz_absent() -> None:
    adapter = MacOSQuartzAdapter()
    adapter._available = False
    adapter._quartz = None
    assert adapter.has_accessibility_permission() is False
    assert adapter.move_cursor(0.5, 0.5).status == AdapterStatus.UNAVAILABLE
    assert adapter.left_click().status == AdapterStatus.UNAVAILABLE
    assert adapter.scroll(1.0).status == AdapterStatus.UNAVAILABLE
    assert adapter.press_key(KEY_RIGHT_ARROW, ActionKind.NEXT_SLIDE).status == AdapterStatus.UNAVAILABLE


def test_adapter_reports_permission_denied_when_not_trusted() -> None:
    adapter = MacOSQuartzAdapter()
    adapter._available = True
    adapter._quartz = object()
    adapter.has_accessibility_permission = lambda: False  # type: ignore[method-assign]
    assert adapter.move_cursor(0.5, 0.5).status == AdapterStatus.PERMISSION_DENIED
    assert adapter.left_click().status == AdapterStatus.PERMISSION_DENIED
    assert adapter.scroll(1.0).status == AdapterStatus.PERMISSION_DENIED
    assert adapter.press_key(KEY_RIGHT_ARROW, ActionKind.NEXT_SLIDE).status == AdapterStatus.PERMISSION_DENIED


def test_adapter_press_key_uses_session_tap_and_clean_arrow_flags() -> None:
    events: list[tuple] = []

    class FakeQuartz:
        kCGEventSourceStateHIDSystemState = 1
        kCGSessionEventTap = 1
        kCGEventFlagMaskNumericPad = 0x200000
        kCGEventFlagMaskSecondaryFn = 0x800000

        def CGEventSourceCreate(self, state: int):
            return ("source", state)

        def CGEventCreateKeyboardEvent(self, source, key_code: int, key_down: bool):
            return {"source": source, "key_code": key_code, "key_down": key_down, "flags": 0}

        def CGEventSetFlags(self, ev: dict, flags: int) -> None:
            ev["flags"] = flags

        def CGEventPost(self, tap: int, ev: dict) -> None:
            events.append((tap, dict(ev)))

    adapter = MacOSQuartzAdapter()
    adapter._available = True
    adapter._quartz = FakeQuartz()
    adapter.has_accessibility_permission = lambda: True  # type: ignore[method-assign]

    res = adapter.press_key(KEY_RIGHT_ARROW, ActionKind.NEXT_SLIDE)
    assert res.status == AdapterStatus.OK
    assert len(events) == 2
    assert events[0][0] == 1  # kCGSessionEventTap
    assert events[0][1]["key_down"] is True
    assert events[1][1]["key_down"] is False
    assert events[0][1]["source"] == ("source", 1)
    assert events[0][1]["flags"] == (0x200000 | 0x800000)
