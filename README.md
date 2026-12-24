# AirPilot

**Control your computer. Without touching it.**

AirPilot is a local-first, privacy-first macOS hand-gesture control app built with a Python vision/action backend and a React interface. It adds one more input method using the Mac camera—useful when presenting, teaching, or demonstrating from away from the keyboard. It is not faster than a trackpad, and it is not a medical or certified assistive device.

## What Works in P0

- **Presenter Mode (default):** on-screen calibrated pointer, horizontal swipe for Previous/Next slide, pinch for highlight pulse, pause/resume, and Simulation Mode by default.
- **Desktop Mode:** calibrated cursor movement (One Euro smoothing), deliberate pinch click (press/release lock + cooldown), and two-finger vertical scroll. Drag-and-drop is intentionally excluded from P0 to prevent accidental drags.
- **Three landmark sources:** `Camera` (live capture), `Replay` (JSON fixture playback), and `Synthetic` (scripted scenarios). Replay and Synthetic run with zero camera permissions.
- **Safe defaults:** launches in **Simulation Mode** (zero system events sent), camera never starts automatically, independent per-action toggles, in-app stop shortcut (`Esc` or `⌘.`), loopback-only service (`127.0.0.1`), and automatic pause on camera/connection errors.
- **Privacy:** all processing runs locally on this Mac. No frames are uploaded, recorded, or logged. Zero analytics, zero accounts, zero secrets, zero external webfont/CDN requests.

## Requirements

- macOS on Apple Silicon (verified on macOS `27.0.1`, **Apple M4**).
- Python `3.11+` (project venv uses **Python `3.13.14`** via `uv 0.11.28`).
- Node.js `20+` and `npm` (verified on **Node `v26.8.1`**, `npm 11.19.0`).

## Quick Start

```bash
# 1. Create Python environment and install pinned dependencies
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt

# 2. Download the official hand tracking model and verify SHA-256
.venv/bin/python scripts/download_model.py

# 3. Build the frontend
cd frontend
npm ci
npm run build
cd ..

# 4. Launch AirPilot on http://127.0.0.1:8765
.venv/bin/python scripts/run.py
```

### Run without camera or permissions

```bash
# Deterministic replay fixture (demo sequence)
.venv/bin/python scripts/run.py --source replay --auto-start

# Scripted synthetic scenarios
.venv/bin/python scripts/run.py --source synthetic --auto-start
```

The UI always displays which input source is active (`Camera`, `Replay`, or `Synthetic`) so a replay screen is never mistaken for live tracking.

## Default Gestures

| Gesture | Presenter Mode | Desktop Mode | Safety behavior |
| --- | --- | --- | --- |
| **Point** (index extended) | On-screen pointer | Calibrated cursor | One Euro smoothed; resets when hand leaves frame |
| **Pinch** (thumb + index) | Highlight pulse | Single left click | Hysteresis (`0.34` enter / `0.44` exit); fires once per press; freezes pointer while held |
| **Swipe Left / Right** | Previous / Next slide (`←` / `→`) | Disabled | Requires horizontal dominance (`1.6×`); triggers once + cooldown (`750 ms`). Focus your deck in **Slide Show / Play mode** (Keynote Edit mode and Finder Quick Look expect Up/Down instead). |
| **Two Fingers** (index + middle) | Neutral | Vertical scroll | Anchor + deadzone; suppresses accidental swipes |
| **Open Palm** | Neutral | Neutral | Never toggles armed state |
| **Closed Fist** | Neutral | Neutral | Never triggers emergency stop or pinch |

## Permissions

AirPilot requests only **Camera** (for live webcam capture) and **Accessibility** (only when you deliberately turn on Live Control). Permissions attach to the app that launched Python (Terminal, iTerm, VS Code, etc.), not Python itself. See [docs/PERMISSIONS.md](docs/PERMISSIONS.md) for measured host details and refusal behavior.

## Checks & Tests

```bash
# Backend lint, typecheck, and test suite
.venv/bin/ruff check backend tests scripts
.venv/bin/mypy backend
.venv/bin/pytest -v

# Frontend typecheck, tests, and production build
cd frontend && npm run typecheck && npm run test -- --run && npm run build
```

## Measured Performance & Honest Limitations

- Measured on **Apple M4 / macOS 27.0.1 / Python 3.13.14 / MediaPipe 1.5.0**:
  - **Live MacBook Air Camera:** `30.0–30.1 fps` sustained capture (`92/92` callbacks in 3 s smoke test), `5.6–9.2 ms` inference (`6.8 ms` latest live run), `0.04 s` camera release (green camera indicator LED confirmed off on Stop).
  - **Live Control (macOS Quartz `kCGSessionEventTap`):** verified `swipe_right → next_slide` (`status: ok`) and `two_finger → scroll` (`status: ok`, Desktop Mode).
  - **Blank `640×480` benchmark:** `8.2 ms` (`IMAGE`) and `15/15` callbacks in `0.71 s` (`LIVE_STREAM`, XNNPACK CPU).
- Slide decks must have window focus in **Play / Slide Show mode** for `←` / `→` arrow keys (Keynote Edit mode and Finder Quick Look ignore `←` / `→`).
- **Two-finger scroll** runs only in **Desktop Mode** (intentionally neutral in Presenter Mode).
- The bundled `backend/fixtures/replay_presenter_demo.json` fixture uses anatomically generated demo poses (`provenance: synthetic_demo_fixture`). You can record a real landmark-only fixture (no video saved) using `.venv/bin/python scripts/record_replay.py`.
- No global OS-wide hotkey is shipped in P0 (in-app `Esc` / `⌘.` requires no Input Monitoring permission).

## Screenshots

*Captured from the running app using the Replay demo fixture (Simulation Mode):*

![AirPilot Presenter view at 1440x900](docs/screenshots/presenter-1440x900.png)

![AirPilot Presenter view at 860x720 narrow window](docs/screenshots/presenter-860x720.png)

## Docs

- [docs/AirPilot_Report.pdf](docs/AirPilot_Report.pdf) — two-page A4 technical summary & tradeoffs report
- [ARCHITECTURE.md](ARCHITECTURE.md) — data flow, module boundaries, state ownership, safety invariants
- [TESTING.md](TESTING.md) — automated tests and manual physical verification checklist
- [PROJECT_PLAN.md](PROJECT_PLAN.md) — P0 order and deferred P1/P2 scope
- [KNOWN_ISSUES.md](KNOWN_ISSUES.md) — honest unverified items and deliberate exclusions
- [docs/PERMISSIONS.md](docs/PERMISSIONS.md) — macOS TCC verification and refusal behavior
- [docs/REFERENCES.md](docs/REFERENCES.md) — model checksum, license audit, and design references
- [docs/adr/](docs/adr/) — architecture decision records
