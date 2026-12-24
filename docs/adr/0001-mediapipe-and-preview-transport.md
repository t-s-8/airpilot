# ADR 0001: MediaPipe Tasks API, Preview Transport, and Local Stack

- **Status:** Accepted
- **Date:** 2026-12-24

## Context

AirPilot runs locally on macOS Apple Silicon (Apple M4, macOS 27.0.1) with zero cloud calls and zero secrets. Three architectural choices have outsized reliability impact:

1. Hand landmark library and version on Apple Silicon macOS.
2. How live camera video and hand landmarks travel from Python to the React frontend.
3. How to develop and test the entire product without requiring camera or Accessibility permissions at every step.

## Decisions

### 1. MediaPipe 1.5.0 Tasks API (`HandLandmarker`)
- Use `mediapipe==1.5.0` (native `py3-none-macosx_11_0_arm64` wheel) on Python 3.13 (`arm64`).
- Use `mp.tasks.vision.HandLandmarker` with `VisionRunningMode.LIVE_STREAM` and `num_hands=1`.
- Do not rely on deprecated `mediapipe.solutions.hands`.
- Download `hand_landmarker.task` (float16, version 1) from Google's official Cloud Storage bucket via `scripts/download_model.py`, verify SHA-256 checksum, and keep the binary gitignored.

### 2. MJPEG preview + WebSocket JSON telemetry
- Serve the camera preview over HTTP as `multipart/x-mixed-replace` at `http://127.0.0.1:<port>/preview.mjpg` and render it in an `<img>` element.
- Send only compact, typed JSON events (landmarks, gesture state, action feedback, status, errors) over WebSocket at `/ws`.
- Draw the 21-landmark skeleton, active-area calibration frame, and pointer indicator on a crisp `<canvas>` layered above the `<img>` in the frontend.
- Do not base64-encode JPEG frames inside WebSocket messages. This prevents payload bloat, head-of-line blocking, and blurred baked-in overlays.

### 3. Single `LandmarkSource` protocol with three implementations
- `CameraSource`: live webcam capture + MediaPipe inference.
- `ReplaySource`: deterministic playback of JSON landmark sequences at a fixed frame rate.
- `SyntheticSource`: programmatic sequences for unit and integration tests (still hand, point motion, clean pinch, jittery pinch, swipe, hand exit).
- All three emit the exact same `LandmarkFrame` Pydantic model, and every UI screen visibly displays the active source (`Live camera`, `Replay`, or `Synthetic`).

### 4. macOS Quartz via `pyobjc-framework-Quartz`
- Wrap `CGEventPost`, `CGEventCreateMouseEvent`, `CGEventCreateKeyboardEvent`, `CGEventCreateScrollWheelEvent`, and `CGPreflightPostEventAccess` behind a `SystemActionAdapter` protocol.
- Adapters never retry and never raise raw OS errors to the UI; they return typed results (`ok`, `permission_denied`, `unavailable`, `error`).
- Bind the local HTTP/WS server strictly to `127.0.0.1`.

### 5. Zero external web fonts or CDN assets
- Use native macOS system sans (`-apple-system`, `SF Pro Text`) and monospace (`SF Mono`, `Menlo`) font stacks so the running app makes zero outbound network requests.

## Consequences

- Frontend builds to `frontend/dist`, which FastAPI mounts directly and prints on startup alongside `/health` commit info.
- Anyone cloning the repository can exercise the full gesture engine and UI with `--source replay` even on a machine with no camera or denied permissions.
