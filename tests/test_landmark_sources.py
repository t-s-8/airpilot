"""Tests for ReplaySource and SyntheticSource implementations."""

from __future__ import annotations

import threading
from pathlib import Path

from backend.config import DEFAULT_REPLAY_PATH
from backend.landmark_source import ReplaySource, SyntheticSource
from backend.models import LandmarkFrame, SourceKind


def test_replay_fixture_streams_valid_landmarks() -> None:
    assert DEFAULT_REPLAY_PATH.exists()
    received: list[LandmarkFrame] = []
    done = threading.Event()

    def on_frame(frame: LandmarkFrame) -> None:
        received.append(frame)
        if len(received) >= 3:
            done.set()

    src = ReplaySource(path=DEFAULT_REPLAY_PATH, loop=False)
    assert src.start(on_frame) is True
    assert done.wait(timeout=2.0)
    src.stop()
    assert received[0].source == SourceKind.REPLAY
    assert len(received[0].landmarks) == 21


def test_replay_missing_file_returns_false(tmp_path: Path) -> None:
    src = ReplaySource(path=tmp_path / "missing.json")
    assert src.start(lambda _f: None) is False


def test_synthetic_source_scenarios() -> None:
    for scenario in ("presenter_cycle", "desktop_cycle", "jittery_pinch", "no_hand"):
        src = SyntheticSource(scenario=scenario, fps=30.0)
        frame = src._frame_for_tick(5, 165)
        assert frame.source == SourceKind.SYNTHETIC
        if scenario == "no_hand":
            assert frame.hand_detected is False
        else:
            assert frame.hand_detected is True
            assert len(frame.landmarks) == 21
