"""MediaPipe 1.5.0 HandLandmarker wrapper (Tasks API, LIVE_STREAM mode)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from backend.config import DEFAULT_MODEL_PATH
from backend.logging_config import get_logger
from backend.models import LandmarkPoint

logger = get_logger("tracker")


class ModelMissingError(RuntimeError):
    """Raised when the required hand tracking model file is missing."""


class HandTracker:
    """Thread-safe lifecycle wrapper around MediaPipe HandLandmarker LIVE_STREAM."""

    def __init__(
        self,
        model_path: Path | None = None,
        on_result: Callable[[list[LandmarkPoint], str | None, int, float], None] | None = None,
    ) -> None:
        self.model_path = model_path or DEFAULT_MODEL_PATH
        self._on_result = on_result
        self._landmarker: Any = None
        self._lock = threading.Lock()
        self._last_ts_ms = 0
        self._pending_starts: dict[int, float] = {}
        self._closed = False

    def start(self) -> None:
        """Load the model and create the LIVE_STREAM landmarker."""
        if not self.model_path.exists():
            raise ModelMissingError(
                "The hand tracking model is not installed. Run the model setup command and retry."
            )
        import mediapipe as mp

        base_options = mp.tasks.BaseOptions(model_asset_path=str(self.model_path))
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            result_callback=self._handle_result,
        )
        with self._lock:
            self._closed = False
            self._last_ts_ms = 0
            self._pending_starts.clear()
            self._mp = mp
            self._landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        logger.info("Hand tracker started (num_hands=1, live stream).")

    def _handle_result(self, result: Any, _output_image: Any, timestamp_ms: int) -> None:
        with self._lock:
            t0 = self._pending_starts.pop(timestamp_ms, None)
            if self._closed:
                return
        inference_ms = (time.perf_counter() - t0) * 1000.0 if t0 is not None else 0.0
        landmarks: list[LandmarkPoint] = []
        handedness: str | None = None
        if result.hand_landmarks:
            first_hand = result.hand_landmarks[0]
            landmarks = [
                LandmarkPoint(x=float(lm.x), y=float(lm.y), z=float(lm.z))
                for lm in first_hand
            ]
            if result.handedness and result.handedness[0]:
                handedness = str(result.handedness[0][0].category_name)
        if self._on_result is not None:
            self._on_result(landmarks, handedness, int(timestamp_ms), inference_ms)

    def submit_rgb(self, rgb_frame: np.ndarray, timestamp_ms: int) -> bool:
        """Submit an RGB uint8 frame asynchronously; drops cleanly if busy or closed."""
        with self._lock:
            if self._closed or self._landmarker is None:
                return False
            # MediaPipe requires strictly monotonically increasing timestamps.
            ts = max(timestamp_ms, self._last_ts_ms + 1)
            self._last_ts_ms = ts
            # Keep pending map bounded if callbacks fall behind.
            if len(self._pending_starts) > 8:
                oldest = min(self._pending_starts)
                self._pending_starts.pop(oldest, None)
            self._pending_starts[ts] = time.perf_counter()
            mp_image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb_frame)
            try:
                self._landmarker.detect_async(mp_image, ts)
                return True
            except Exception as exc:
                self._pending_starts.pop(ts, None)
                logger.warning(f"detect_async dropped frame ({type(exc).__name__})")
                return False

    def close(self) -> None:
        """Close the landmarker and release native resources safely."""
        with self._lock:
            self._closed = True
            lm = self._landmarker
            self._landmarker = None
            self._pending_starts.clear()
        if lm is not None:
            try:
                lm.close()
            except Exception as exc:
                logger.warning(f"Error closing hand tracker ({type(exc).__name__})")
        logger.info("Hand tracker stopped.")
