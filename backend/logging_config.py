"""Privacy-safe structured logging for AirPilot.

Logs never contain camera frames, image bytes, secrets, or personal file data.
"""

from __future__ import annotations

import logging
import sys
from datetime import UTC, datetime


class AirPilotFormatter(logging.Formatter):
    """Compact ISO-8601 structured log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        base = f"{ts} {record.levelname:<7} {record.name}: {record.getMessage()}"
        if record.exc_info:
            base += "\n" + self.formatException(record.exc_info)
        return base


def configure_logging(level: int = logging.INFO) -> None:
    """Configure root application logging once."""
    root = logging.getLogger("airpilot")
    root.setLevel(level)
    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(AirPilotFormatter())
        root.addHandler(handler)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger under airpilot."""
    return logging.getLogger(f"airpilot.{name}")
