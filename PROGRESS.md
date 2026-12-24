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
- [x] Adversarial fixes caught by tests & screenshot review: closed fist never misclassified as pinch; pinch release clears stable pose immediately; post-swipe lockout prevents double-swipe inside one stroke; FSM checks `PINCH_HELD` before generic cooldown so held pinch never double-clicks; swipe suppressed while scrolling; scroll log throttled in event strip; `GestureMapping` corrected so Presenter Highlight maps to `Pinch` (matching FSM) instead of `Open palm`; custom rounded acid-lime slider knobs; instant hardware-style finger/pinch LED updates; `prefers-reduced-motion` covers spinner too; replay fixture prep move smoothed so each cycle fires exactly one Next slide, one Previous slide, and one Highlight pulse.
- [x] Screenshots captured and visually inspected from running app (`docs/screenshots/presenter-1440x900.png`, `docs/screenshots/presenter-860x720.png`).
- [x] Exact 2-page A4 PDF report generated and visually inspected (`docs/AirPilot_Report.pdf`, 2 pages verified via Quartz PDFKit).
- [x] Docs: `README.md`, `PROJECT_PLAN.md`, `ARCHITECTURE.md`, `TESTING.md`, `KNOWN_ISSUES.md`, `docs/PERMISSIONS.md`, `docs/REFERENCES.md`, `docs/adr/0001-*.md`, `docs/adr/0002-*.md`.

## In Progress

- [ ] Final commit/push of screenshots, PDF report, and README update; physical MacBook camera check by owner.

## Next Actions

1. Ask owner to grant Camera permission and run the physical MacBook Air camera + Live Control checklist from `TESTING.md` (one action at a time).
2. Measure real-hand FPS and update `README.md` / `KNOWN_ISSUES.md`.
3. Optionally record a real landmark-only replay fixture using `scripts/record_replay.py`.
4. Tag `v1.0.0` only after physical camera & Live Control checks pass.

## Last Verified Commit

`ddd2c7c117d5e66e726a7c897d1b7c2127f84886` (code commit documented in `docs/AirPilot_Report.pdf`).
