"""Tests for SettingsService validation, persistence, and safe boot defaults."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.models import AppMode, CalibrationZone, ControlMode, SettingsPatch
from backend.settings_service import SettingsService


def test_settings_persist_and_always_boot_in_simulation_mode(temp_settings_path: Path) -> None:
    svc = SettingsService(path=temp_settings_path)
    assert svc.settings.control_mode == ControlMode.SIMULATION

    svc.apply_patch(
        SettingsPatch(
            app_mode=AppMode.DESKTOP,
            control_mode=ControlMode.LIVE,
            cursor_sensitivity=1.7,
            cooldown_ms=900,
        )
    )
    assert temp_settings_path.exists()

    # Simulate process restart: non-safety settings survive, control_mode resets to SIMULATION.
    reloaded = SettingsService(path=temp_settings_path)
    assert reloaded.settings.app_mode == AppMode.DESKTOP
    assert reloaded.settings.cursor_sensitivity == 1.7
    assert reloaded.settings.cooldown_ms == 900
    assert reloaded.settings.control_mode == ControlMode.SIMULATION


def test_corrupt_settings_file_falls_back_to_defaults(temp_settings_path: Path) -> None:
    temp_settings_path.write_text("{not valid json", encoding="utf-8")
    svc = SettingsService(path=temp_settings_path)
    assert svc.settings.control_mode == ControlMode.SIMULATION
    assert svc.settings.app_mode == AppMode.PRESENTER


def test_calibration_zone_rejects_too_narrow_span() -> None:
    with pytest.raises(ValidationError):
        CalibrationZone(x_min=0.45, x_max=0.55, y_min=0.2, y_max=0.8)


def test_settings_json_contains_no_secrets(temp_settings_path: Path) -> None:
    svc = SettingsService(path=temp_settings_path)
    svc.save()
    raw = json.loads(temp_settings_path.read_text(encoding="utf-8"))
    for key in raw:
        assert "token" not in key.lower()
        assert "secret" not in key.lower()
        assert "password" not in key.lower()
