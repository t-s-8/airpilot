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
- [x] Frontend Motion Instrument UI (`frontend/**`): AppShell, LiveStage (9 distinct visual states + sharp canvas overlay + conditional MJPEG preview), SessionControls, GestureStatus, ActionFeedback, ModeSelector, CalibrationPanel, GestureMapping, SensitivitySettings (collapsed Diagnostics), ConnectionAndPermissionStatus.
- [x] Scripts & CI: `scripts/download_model.py`, `scripts/run.py`, `scripts/record_replay.py`, `scripts/build_report_pdf.py`, `.github/workflows/ci.yml`.
- [x] Verification: `ruff check` passed, `mypy backend` clean (16 files), `pytest` **45/45 passed**, `tsc --noEmit` passed, `vitest --run` **6/6 passed**, `vite build` clean.
- [x] Adversarial fixes caught by tests & screenshot review: closed fist never misclassified as pinch; pinch release clears stable pose immediately; post-swipe lockout prevents double-swipe inside one stroke; FSM checks `PINCH_HELD` before generic cooldown so held pinch never double-clicks; swipe suppressed while scrolling; scroll log throttled in event strip; `GestureMapping` corrected so Presenter Highlight maps to `Pinch` (matching FSM) instead of `Open palm`; custom rounded slider knobs; instant hardware-style finger/pinch LED updates; `prefers-reduced-motion` covers spinner too.
- [x] Docs: `README.md`, `PROJECT_PLAN.md`, `ARCHITECTURE.md`, `TESTING.md`, `KNOWN_ISSUES.md`, `docs/PERMISSIONS.md`, `docs/REFERENCES.md`, `docs/adr/0001-*.md`, `docs/adr/0002-*.md`.

## In Progress

- [ ] Final screenshot refresh, 2-page A4 PDF report generation & visual page check, clean-clone run test, and `v1.0.0` release tag.

## Next Actions

1. Restart server on fresh commit, verify `/health` + served asset hash `index-DUx25gGW.js`, capture final screenshots.
2. Run `scripts/build_report_pdf.py` at current commit SHA and visually inspect both rendered PNG pages.
3. Verify clean-clone instructions inside a temp directory.
4. Commit final screenshots/PDF/docs, push to `airpilot/main`, tag `v1.0.0`, and verify with `git ls-remote`.
5. Ask the owner for the physical MacBook camera check (one action at a time).

## Last Verified Commit

`a85205d4de73c1c689cfa9e8699813031fbd18c1` (backend checkpoint; updating with frontend checkpoint below).
