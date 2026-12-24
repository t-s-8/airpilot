# AirPilot Project Plan

Delivery order for the complete P0 scope. Each item is built, tested, reviewed, documented, committed, and verified on remote `airpilot/main`.

## P0 Scope (Current Build)

1. **Repository & machine inspection** — verify remote name/URL, macOS version, Apple Silicon chip, Python, Node, MediaPipe 1.5.0 wheel and inference, and preflight permission status.
2. **Project scaffold** — FastAPI loopback backend, React/TypeScript/Vite frontend, pinned dependencies, ruff/mypy/pytest/eslint/vitest, `/health` endpoint stamped with build git commit, and CI workflow.
3. **Landmark source interface** — `CameraSource`, `ReplaySource`, and `SyntheticSource` behind one protocol so the entire gesture engine and UI run and pass tests with zero camera permissions.
4. **Camera & tracking pipeline** — OpenCV capture, MediaPipe `HandLandmarker` (`LIVE_STREAM`), MJPEG preview at `/preview.mjpg`, WebSocket landmark stream, measured FPS, bounded drop-stale queues, distinct error states, and clean stop/release under 2 seconds.
5. **Gesture features & classifiers** — palm-size normalized geometry, finger curl/extension angles, pinch ratio, wrist velocity, One Euro Filter smoothing, and separately testable classifiers for Point, Pinch, Open Palm, Closed Fist, Two-Finger, and Horizontal Swipe.
6. **Gesture state machine** — explicit transitions, temporal stability windows, hysteresis, press/release click state, cooldowns, arming gate, and single-action-per-window conflict resolution.
7. **Calibration** — interactive two-corner comfortable movement range with live preview bounds and persisted normalized coordinates.
8. **Presenter Mode** — on-screen pointer, previous/next slide actions, non-blocking confirmation feedback, pause/resume, Simulation Mode default.
9. **System adapters & Live Control** — macOS Quartz event adapter behind a typed interface returning `ok | permission_denied | unavailable`, gated behind explicit Live Control opt-in and per-action enables.
10. **Desktop Mode** — calibrated cursor movement with sensitivity, deliberate pinch click (press + release + cooldown), and two-finger vertical scroll. Drag is deferred unless provably immune to accidental activation.
11. **Application controls & status** — start/stop camera, start/pause/resume session, Simulation vs Live toggle, per-action toggles, emergency pause, in-app stop shortcut, and explicit source indicator.
12. **Visual system (Motion Instrument)** — warm mineral/graphite palette, deep ink stage, acid lime active signal, 9 distinct visual states, stripped developer surface, verified at laptop (1440×900) and narrow (860×720) viewports.
13. **Settings persistence** — atomic JSON storage in `~/Library/Application Support/AirPilot/settings.json`, validated and applied on startup.
14. **macOS hardening** — camera disconnect/loss, backend/socket disconnect safe pause, repeated start/stop release checks, loopback-only binding, origin validation, schema validation.
15. **Documentation & handoff** — README, screenshots from running app, `v0.1.0` and `v1.0.0` tags, and 2-page A4 PDF report.

## Deliberately Deferred (P1 / P2)

Do not build until P0 is verified and complete:
- Per-gesture sensitivity/cooldown tuning UI beyond core smoothing, cursor sensitivity, and global cooldown presets.
- Left/right hand preference selection.
- Custom gesture-to-action remapping editor.
- Persisted session history log.
- Camera device picker beyond automatic selection/fallback.
- Media play/pause control.
- Menu bar helper app, launch at login, notarized `.app` installer, user profiles.
- Drag-and-drop (omitted from P0 unless separately armed so accidental drag is impossible).
