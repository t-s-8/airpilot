# AirPilot Progress

Updated continuously so work can resume cleanly across sessions.

## Repository & Environment

- **Remote:** `airpilot` → `https://github.com/t-s-8/airpilot.git`
- **Branch:** `main`
- **Machine:** macOS `27.0.1` (`26A434`), `arm64`, **Apple M4**
- **Runtimes:** Python `3.13.14` (`.venv` via `uv 0.11.28`), Node `v26.8.1`, npm `11.19.0`
- **MediaPipe:** `1.5.0` (`py3-none-macosx_11_0_arm64`), `mp.solutions` absent, `mp.tasks.vision.HandLandmarker` verified (`IMAGE` `8.2 ms`, `LIVE_STREAM` `15/15` in `0.71 s` on blank frames)
- **Model SHA-256:** `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`
- **Permissions checked:** Accessibility `True` (for `/Users/t_s_8/.gemini/bin/agy`); Camera `status 0 (notDetermined)`.

## Completed Items

- [x] Step A: Repository, remote (`airpilot`), macOS/Apple M4, MediaPipe 1.5.0, model checksum, and reference license audit.
- [x] Backend architecture & core modules (`backend/*.py`): models, config, logging, settings persistence, CameraManager, HandTracker, LandmarkSource (replay/synthetic), GestureFeatures, OneEuroFilter2D + GestureRecognizer, GestureStateMachine, MacOSQuartzAdapter, ActionRouter, AirPilotEngine, WebSocketHub, FastAPI server.
- [x] Scripts & CI: `scripts/download_model.py`, `scripts/run.py`, `scripts/record_replay.py`, `.github/workflows/ci.yml`.
- [x] Backend verification: `ruff check` passed, `mypy backend` clean (16 files), `pytest` **45/45 passed**.
- [x] Adversarial fixes caught by tests: closed fist never misclassified as pinch; pinch release clears stable pose immediately; post-swipe lockout prevents double-swipe inside one stroke; FSM checks `PINCH_HELD` before generic cooldown so held pinch never double-clicks; swipe suppressed while scrolling; scroll log throttled in event strip.
- [x] Docs: `README.md`, `PROJECT_PLAN.md`, `ARCHITECTURE.md`, `TESTING.md`, `KNOWN_ISSUES.md`, `docs/PERMISSIONS.md`, `docs/REFERENCES.md`, `docs/adr/0001-*.md`, `docs/adr/0002-*.md`.

## In Progress

- [ ] Frontend Motion Instrument UI (`frontend/**`) — owned by Frontend Product Engineer subagent.

## Next Actions

1. Receive Frontend subagent result, integrate, and inspect `frontend/dist/index.html`.
2. Launch the running app on `127.0.0.1` (`--source replay` and `--source synthetic`), inspect `/health` and served assets, capture desktop (`1440×900`) and narrow (`860×720`) screenshots using the browser subagent, and visually critique every state.
3. Run code review check (`coderabbit` / independent adversarial review pass), fix any findings.
4. Generate and visually inspect the exact 2-page A4 PDF project report (`docs/AirPilot_Report.pdf`).
5. Tag `v0.1.0` / push verified `main`, and verify clean-clone run instructions.
6. Walk the owner through the physical MacBook camera check (one action at a time).

## Last Verified Commit

(pending first push below)
