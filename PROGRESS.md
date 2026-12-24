# AirPilot Progress

Updated continuously so work can resume cleanly across sessions.

## Repository & Environment

- **Remote:** `airpilot` → `https://github.com/t-s-8/airpilot.git`
- **Branch:** `main`
- **Machine:** macOS `27.0.1` (`26A434`), `arm64`, **Apple M4**
- **Runtimes:** Python `3.13.14` (`.venv` via `uv 0.11.28`), Node `v26.8.1`, npm `11.19.0`
- **MediaPipe:** `1.5.0` (`py3-none-macosx_11_0_arm64`), `mp.solutions` absent, `mp.tasks.vision.HandLandmarker` verified live at **`30.0–30.1 fps`**, **`5.6–9.2 ms`** inference, **`0.04 s`** stop release.
- **Model SHA-256:** `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`
- **Permissions checked:** Camera granted & verified live (LED off on Stop); Accessibility granted & verified live (`kCGSessionEventTap`).

## Completed Items

- [x] Step A: Repository, remote (`airpilot`), macOS/Apple M4, MediaPipe 1.5.0, model checksum, and reference license audit.
- [x] Backend architecture & core modules (`backend/*.py`).
- [x] Frontend Motion Instrument UI (`frontend/**`), zero external network calls, 9 distinct visual states, stripped developer surface.
- [x] Scripts & CI: `scripts/download_model.py`, `scripts/run.py`, `scripts/record_replay.py`, `scripts/build_report_pdf.py`, `.github/workflows/ci.yml`.
- [x] Automated verification: `ruff check` clean, `mypy backend` clean (16 files), `pytest` **46/46 passed**, `tsc --noEmit` clean, `vitest --run` **6/6 passed**, `vite build` clean, clean-clone check in `/tmp` passed.
- [x] Physical MacBook Air hardware verification: live camera tracking (`30.0–30.1 fps`), real-hand gestures (Point, Open palm, Pinch, Swipe, Two-finger scroll), green camera LED off on Stop, and `kCGSessionEventTap` live events (`next_slide` + 8× `scroll` with `status: ok`).
- [x] Quartz fix (`eb6415f`): switched `MacOSQuartzAdapter` from `kCGHIDEventTap` (0 ms hold) to `kCGSessionEventTap` + `CGEventSourceCreate(kCGEventSourceStateHIDSystemState)` + clean arrow flags + `25 ms` key hold / `15 ms` click hold.
- [x] Screenshots captured and visually inspected (`docs/screenshots/presenter-1440x900.png`, `docs/screenshots/presenter-860x720.png`).
- [x] Exact 2-page A4 PDF report updated with live Apple M4 numbers (`docs/AirPilot_Report.pdf`).

## Next Actions

1. Optional: run `scripts/record_replay.py` to replace the synthetic demo replay fixture with a real landmark-only hand recording.
2. Optional: confirm Desktop Mode pinch-click on a target button and test Keynote **Play** mode / Quick Look Up/Down arrows if desired.

## Last Verified Commit

`eb6415fa4d03fe48bae5942ba421bec1da6b26a5` (Quartz session tap fix; updated below with final docs/PDF + `v1.0.0` tag).
