"""Validated, atomic local JSON settings persistence outside the repository."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from pydantic import ValidationError

from backend.config import default_settings_path
from backend.logging_config import get_logger
from backend.models import AirPilotSettings, ControlMode, SettingsPatch

logger = get_logger("settings")


class SettingsService:
    """Loads, validates, updates, and atomically persists AirPilot settings."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_settings_path()
        self._settings: AirPilotSettings = self._load()

    @property
    def settings(self) -> AirPilotSettings:
        return self._settings

    def _load(self) -> AirPilotSettings:
        if not self.path.exists():
            return AirPilotSettings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            loaded = AirPilotSettings.model_validate(raw)
            # Safety invariant: always boot into Simulation Mode regardless of saved state.
            return loaded.model_copy(update={"control_mode": ControlMode.SIMULATION})
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning(f"Settings file unreadable; falling back to defaults ({type(exc).__name__})")
            return AirPilotSettings()

    def save(self) -> None:
        """Atomically write validated settings JSON to local user storage."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = self._settings.model_dump(mode="json")
        fd, tmp_name = tempfile.mkstemp(
            prefix=".airpilot-settings-",
            suffix=".tmp",
            dir=str(self.path.parent),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2, sort_keys=True)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, self.path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    def apply_patch(self, patch: SettingsPatch) -> AirPilotSettings:
        """Validate and apply a partial settings update, persisting immediately."""
        merged = self._settings.model_dump()
        updates = patch.model_dump(exclude_none=True)
        merged.update(updates)
        validated = AirPilotSettings.model_validate(merged)
        self._settings = validated
        self.save()
        return self._settings
