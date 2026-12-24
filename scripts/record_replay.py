#!/usr/bin/env python3
"""Optional helper to record real hand landmarks (never video frames) to JSON."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.camera_manager import CameraManager  # noqa: E402
from backend.hand_tracker import HandTracker  # noqa: E402
from backend.models import LandmarkPoint  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Record real hand landmarks (no frames) to JSON.")
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--output", type=Path, default=ROOT / "backend" / "fixtures" / "replay_recorded.json")
    args = parser.parse_args()

    frames: list[dict] = []

    def on_result(lms: list[LandmarkPoint], handedness: str | None, ts_ms: int, _inf_ms: float) -> None:
        frames.append(
            {
                "timestamp_ms": ts_ms,
                "hand_detected": len(lms) == 21,
                "handedness": handedness,
                "landmarks": [{"x": round(p.x, 5), "y": round(p.y, 5), "z": round(p.z, 5)} for p in lms],
            }
        )

    tracker = HandTracker(on_result=on_result)
    tracker.start()
    camera = CameraManager(on_frame=lambda rgb, ts, _w, _h: tracker.submit_rgb(rgb, ts))
    if not camera.start():
        tracker.close()
        print("Could not start camera:", camera.message, file=sys.stderr)
        return 1

    print(f"Recording landmarks for {args.seconds:.1f}s (no video frames are stored)…")
    try:
        time.sleep(args.seconds)
    finally:
        camera.stop()
        tracker.close()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "name": f"Recorded hand sequence ({len(frames)} frames)",
        "provenance": "live_camera_landmarks_only",
        "fps": 24.0,
        "frames": frames,
    }
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved {len(frames)} landmark frames to {args.output}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
