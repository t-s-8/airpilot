#!/usr/bin/env python3
"""Download the official MediaPipe Hand Landmarker model and verify SHA-256."""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.config import DEFAULT_MODEL_PATH, MODEL_SHA256, MODEL_URL  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    target = DEFAULT_MODEL_PATH
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        digest = sha256_file(target)
        if digest == MODEL_SHA256:
            print(f"OK: {target.relative_to(ROOT)} verified ({digest[:16]}…).")
            return 0
        print(f"Checksum mismatch on existing {target}; re-downloading…")

    tmp = target.with_suffix(".task.tmp")
    print(f"Downloading {MODEL_URL}")
    urllib.request.urlretrieve(MODEL_URL, tmp)
    digest = sha256_file(tmp)
    if digest != MODEL_SHA256:
        tmp.unlink(missing_ok=True)
        print(f"ERROR: checksum mismatch. Expected {MODEL_SHA256}, got {digest}.", file=sys.stderr)
        return 1
    tmp.replace(target)
    print(f"OK: saved {target.relative_to(ROOT)} ({target.stat().st_size} bytes, sha256={digest}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
