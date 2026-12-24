"""Shared pytest fixtures for AirPilot backend test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.models import ActionKind, AdapterResult, AdapterStatus, AirPilotSettings


class SpyAdapter:
    """Test double that records every OS adapter call without touching macOS."""

    def __init__(self, accessibility_granted: bool = True) -> None:
        self.accessibility_granted = accessibility_granted
        self.calls: list[tuple[str, tuple]] = []

    def has_accessibility_permission(self) -> bool:
        return self.accessibility_granted

    def move_cursor(self, norm_x: float, norm_y: float) -> AdapterResult:
        self.calls.append(("move_cursor", (norm_x, norm_y)))
        if not self.accessibility_granted:
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=ActionKind.POINTER_MOVE,
                message="Allow Accessibility access in System Settings to move the cursor.",
            )
        return AdapterResult(
            status=AdapterStatus.OK,
            action=ActionKind.POINTER_MOVE,
            message="Cursor moved.",
        )

    def left_click(self) -> AdapterResult:
        self.calls.append(("left_click", ()))
        if not self.accessibility_granted:
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=ActionKind.CLICK,
                message="Allow Accessibility access in System Settings to click.",
            )
        return AdapterResult(status=AdapterStatus.OK, action=ActionKind.CLICK, message="Clicked.")

    def scroll(self, delta: float) -> AdapterResult:
        self.calls.append(("scroll", (delta,)))
        if not self.accessibility_granted:
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=ActionKind.SCROLL,
                message="Allow Accessibility access in System Settings to scroll.",
            )
        return AdapterResult(status=AdapterStatus.OK, action=ActionKind.SCROLL, message="Scrolled.")

    def press_key(self, key_code: int, action: ActionKind) -> AdapterResult:
        self.calls.append(("press_key", (key_code, action)))
        if not self.accessibility_granted:
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=action,
                message="Allow Accessibility access in System Settings to change slides.",
            )
        return AdapterResult(status=AdapterStatus.OK, action=action, message="Key sent.")


@pytest.fixture
def spy_adapter() -> SpyAdapter:
    return SpyAdapter(accessibility_granted=True)


@pytest.fixture
def denied_adapter() -> SpyAdapter:
    return SpyAdapter(accessibility_granted=False)


@pytest.fixture
def temp_settings_path(tmp_path: Path) -> Path:
    return tmp_path / "settings.json"


@pytest.fixture
def default_settings() -> AirPilotSettings:
    return AirPilotSettings()
