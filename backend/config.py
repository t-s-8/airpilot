"""Application paths, constants, and build-time commit stamping."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = REPO_ROOT / "models"
DEFAULT_MODEL_PATH = MODELS_DIR / "hand_landmarker.task"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
DEFAULT_REPLAY_PATH = FIXTURES_DIR / "replay_presenter_demo.json"
FRONTEND_DIST_DIR = REPO_ROOT / "frontend" / "dist"

APP_NAME = "AirPilot"
APP_VERSION = "1.0.0"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765

# Official Google MediaPipe Hand Landmarker float16 v1 model
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
MODEL_LICENSE = "Apache-2.0 (Google MediaPipe Hand Landmarker model)"

ALLOWED_WS_ORIGINS = frozenset(
    {
        "http://127.0.0.1:8765",
        "http://localhost:8765",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    }
)


def default_settings_path() -> Path:
    """Return user-local settings path outside the repository."""
    override = os.environ.get("AIRPILOT_SETTINGS_PATH")
    if override:
        return Path(override).expanduser()
    return Path.home() / "Library" / "Application Support" / "AirPilot" / "settings.json"


def resolve_build_commit() -> str:
    """Return the build-stamped commit hash from env or git HEAD."""
    env_commit = os.environ.get("AIRPILOT_GIT_COMMIT", "").strip()
    if env_commit:
        return env_commit
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2.0,
        )
        return out.strip() or "unknown"
    except Exception:
        return "unknown"
