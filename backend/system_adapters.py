"""macOS system-action adapter layer behind a small, typed protocol.

Adapters never retry on their own and never raise raw OS errors into the UI.
"""

from __future__ import annotations

import platform
import subprocess
import time
from typing import Protocol

from backend.models import ActionKind, AdapterResult, AdapterStatus

# macOS virtual key codes (HIToolbox Events.h)
KEY_LEFT_ARROW = 123
KEY_RIGHT_ARROW = 124

SYSTEM_SETTINGS_PANES = {
    "camera": "x-apple.systempreferences:com.apple.preference.security?Privacy_Camera",
    "accessibility": "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
}


class SystemActionAdapter(Protocol):
    """Contract implemented by real macOS Quartz adapter and test spies."""

    def has_accessibility_permission(self) -> bool: ...
    def move_cursor(self, norm_x: float, norm_y: float) -> AdapterResult: ...
    def left_click(self) -> AdapterResult: ...
    def scroll(self, delta: float) -> AdapterResult: ...
    def press_key(self, key_code: int, action: ActionKind) -> AdapterResult: ...


# Arrow virtual key codes needing clean navigation flags
_ARROW_KEY_CODES = frozenset({123, 124, 125, 126})


class MacOSQuartzAdapter:
    """Real macOS Quartz event adapter. Requires Accessibility permission for live events."""

    def __init__(self) -> None:
        self._available = platform.system() == "Darwin"
        self._quartz = None
        if self._available:
            try:
                import Quartz

                self._quartz = Quartz
            except ImportError:
                self._available = False

    def _event_source(self):
        q = self._quartz
        assert q is not None
        return q.CGEventSourceCreate(q.kCGEventSourceStateHIDSystemState)

    def _event_tap(self):
        q = self._quartz
        assert q is not None
        # kCGSessionEventTap delivers synthetic user input reliably to the
        # active frontmost GUI app session on modern macOS (Keynote, PowerPoint, browsers).
        return q.kCGSessionEventTap

    def has_accessibility_permission(self) -> bool:
        if not self._available or self._quartz is None:
            return False
        try:
            return bool(self._quartz.CGPreflightPostEventAccess())
        except Exception:
            return False

    def _screen_size(self) -> tuple[float, float]:
        q = self._quartz
        assert q is not None
        display = q.CGMainDisplayID()
        bounds = q.CGDisplayBounds(display)
        return float(bounds.size.width), float(bounds.size.height)

    def _last_mouse_point(self) -> tuple[float, float]:
        q = self._quartz
        assert q is not None
        ev = q.CGEventCreate(None)
        loc = q.CGEventGetLocation(ev)
        return float(loc.x), float(loc.y)

    def move_cursor(self, norm_x: float, norm_y: float) -> AdapterResult:
        if not self._available or self._quartz is None:
            return AdapterResult(
                status=AdapterStatus.UNAVAILABLE,
                action=ActionKind.POINTER_MOVE,
                message="Pointer control is unavailable on this platform.",
            )
        if not self.has_accessibility_permission():
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=ActionKind.POINTER_MOVE,
                message="Allow Accessibility access in System Settings to move the cursor.",
            )
        try:
            q = self._quartz
            width, height = self._screen_size()
            x = max(0.0, min(width - 1.0, norm_x * width))
            y = max(0.0, min(height - 1.0, norm_y * height))
            event = q.CGEventCreateMouseEvent(
                self._event_source(), q.kCGEventMouseMoved, (x, y), q.kCGMouseButtonLeft
            )
            q.CGEventPost(self._event_tap(), event)
            return AdapterResult(
                status=AdapterStatus.OK,
                action=ActionKind.POINTER_MOVE,
                message="Cursor moved.",
            )
        except Exception:
            return AdapterResult(
                status=AdapterStatus.ERROR,
                action=ActionKind.POINTER_MOVE,
                message="Could not move the cursor.",
            )

    def left_click(self) -> AdapterResult:
        if not self._available or self._quartz is None:
            return AdapterResult(
                status=AdapterStatus.UNAVAILABLE,
                action=ActionKind.CLICK,
                message="Click control is unavailable on this platform.",
            )
        if not self.has_accessibility_permission():
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=ActionKind.CLICK,
                message="Allow Accessibility access in System Settings to click.",
            )
        try:
            q = self._quartz
            source = self._event_source()
            tap = self._event_tap()
            point = self._last_mouse_point()
            down = q.CGEventCreateMouseEvent(
                source, q.kCGEventLeftMouseDown, point, q.kCGMouseButtonLeft
            )
            up = q.CGEventCreateMouseEvent(
                source, q.kCGEventLeftMouseUp, point, q.kCGMouseButtonLeft
            )
            q.CGEventPost(tap, down)
            time.sleep(0.015)
            q.CGEventPost(tap, up)
            return AdapterResult(
                status=AdapterStatus.OK,
                action=ActionKind.CLICK,
                message="Clicked.",
            )
        except Exception:
            return AdapterResult(
                status=AdapterStatus.ERROR,
                action=ActionKind.CLICK,
                message="Could not send click.",
            )

    def scroll(self, delta: float) -> AdapterResult:
        if not self._available or self._quartz is None:
            return AdapterResult(
                status=AdapterStatus.UNAVAILABLE,
                action=ActionKind.SCROLL,
                message="Scroll control is unavailable on this platform.",
            )
        if not self.has_accessibility_permission():
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=ActionKind.SCROLL,
                message="Allow Accessibility access in System Settings to scroll.",
            )
        try:
            q = self._quartz
            wheel_delta = int(round(delta * 10.0))
            if wheel_delta == 0:
                return AdapterResult(
                    status=AdapterStatus.OK,
                    action=ActionKind.SCROLL,
                    message="Scroll steady.",
                )
            event = q.CGEventCreateScrollWheelEvent(
                self._event_source(), q.kCGScrollEventUnitPixel, 1, wheel_delta
            )
            q.CGEventPost(self._event_tap(), event)
            return AdapterResult(
                status=AdapterStatus.OK,
                action=ActionKind.SCROLL,
                message="Scrolled.",
            )
        except Exception:
            return AdapterResult(
                status=AdapterStatus.ERROR,
                action=ActionKind.SCROLL,
                message="Could not scroll.",
            )

    def press_key(self, key_code: int, action: ActionKind) -> AdapterResult:
        if not self._available or self._quartz is None:
            return AdapterResult(
                status=AdapterStatus.UNAVAILABLE,
                action=action,
                message="Keyboard control is unavailable on this platform.",
            )
        if not self.has_accessibility_permission():
            return AdapterResult(
                status=AdapterStatus.PERMISSION_DENIED,
                action=action,
                message="Allow Accessibility access in System Settings to change slides.",
            )
        try:
            q = self._quartz
            source = self._event_source()
            tap = self._event_tap()
            down = q.CGEventCreateKeyboardEvent(source, key_code, True)
            up = q.CGEventCreateKeyboardEvent(source, key_code, False)
            if key_code in _ARROW_KEY_CODES:
                # Strip any stale Cmd/Ctrl/Option/Shift modifiers while preserving arrow flags
                # so slide apps (PowerPoint, Keynote, PDF viewers) treat it as a plain arrow press.
                clean_flags = (
                    q.kCGEventFlagMaskNumericPad | q.kCGEventFlagMaskSecondaryFn
                )
                q.CGEventSetFlags(down, clean_flags)
                q.CGEventSetFlags(up, clean_flags)
            else:
                q.CGEventSetFlags(down, 0)
                q.CGEventSetFlags(up, 0)
            q.CGEventPost(tap, down)
            time.sleep(0.025)
            q.CGEventPost(tap, up)
            label = "Previous slide." if action == ActionKind.PREVIOUS_SLIDE else "Next slide."
            return AdapterResult(status=AdapterStatus.OK, action=action, message=label)
        except Exception:
            return AdapterResult(
                status=AdapterStatus.ERROR,
                action=action,
                message="Could not send slide key.",
            )


def open_system_settings_pane(pane: str) -> bool:
    """Open the exact macOS Privacy & Security settings pane."""
    url = SYSTEM_SETTINGS_PANES.get(pane)
    if not url or platform.system() != "Darwin":
        return False
    try:
        subprocess.Popen(["open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False
