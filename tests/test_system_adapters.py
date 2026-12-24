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
