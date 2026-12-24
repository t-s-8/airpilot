#!/usr/bin/env python3
"""Single-command loopback launcher for AirPilot."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

from backend.config import (  # noqa: E402
    DEFAULT_HOST,
    DEFAULT_MODEL_PATH,
    DEFAULT_PORT,
    FRONTEND_DIST_DIR,
    resolve_build_commit,
)
from backend.main import create_app  # noqa: E402
from backend.models import SourceKind  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AirPilot local service on 127.0.0.1.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument(
        "--source",
        choices=[s.value for s in SourceKind],
        default=None,
        help="Override initial landmark source (camera, replay, or synthetic).",
    )
    parser.add_argument(
        "--auto-start",
        action="store_true",
        help="Start the selected replay/synthetic source automatically on launch.",
    )
    args = parser.parse_args()

    commit = resolve_build_commit()
    os.environ["AIRPILOT_GIT_COMMIT"] = commit

    dist_dir = FRONTEND_DIST_DIR.resolve()
    index_file = dist_dir / "index.html"
    print(f"AirPilot commit: {commit}")
    print(f"Serving frontend from: {dist_dir} (index.html present: {index_file.is_file()})")
    print(f"Tracking model present: {DEFAULT_MODEL_PATH.is_file()} ({DEFAULT_MODEL_PATH})")
    print(f"Open: http://{DEFAULT_HOST}:{args.port}")

    initial_source = SourceKind(args.source) if args.source else None
    app = create_app(static_dir=dist_dir, initial_source=initial_source)

    if args.auto_start and initial_source in (SourceKind.REPLAY, SourceKind.SYNTHETIC):
        app.state.engine.start_session()

    uvicorn.run(app, host=DEFAULT_HOST, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
