# AirPilot Testing

## Automated Verification

### Backend (`pytest`, `ruff`, `mypy`)
```bash
.venv/bin/ruff check backend tests scripts
.venv/bin/mypy backend
.venv/bin/pytest -v
```

Coverage by module:
- `tests/test_gesture_features.py` — palm-size scaling, empty input guard, point/two-finger/open-palm/closed-fist finger states, scale-invariant pinch ratio.
- `tests/test_gesture_recognizer.py` — static classifiers, single-frame glitch rejection, pinch hysteresis across `0.36..0.41` jitter band, horizontal swipe left/right & single trigger, vertical swipe rejection, One Euro Filter jitter dampening & reset.
- `tests/test_gesture_state_machine.py` — disarmed silence, pinch press-edge single click & pointer freeze while held, swipe cooldown blocking second action in same window, neutral open-palm/closed-fist poses, no-hand pointer freeze, two-finger scroll anchor/delta, calibration clamping.
- `tests/test_action_router.py` — proves via `SpyAdapter` that Simulation Mode, disarmed sessions, and disabled actions make **zero** OS adapter calls; verifies live enabled calls pass through.
- `tests/test_landmark_sources.py` — replay fixture streams valid 21-landmark frames, missing replay returns False, all synthetic scenarios emit valid frames.
- `tests/test_settings_service.py` — atomic persistence across simulated restart, forced Simulation boot default, corrupt JSON fallback, calibration span validation, no secret keys saved.
- `tests/test_camera_manager.py` — permission-denied never opens hardware, busy camera releases handle, disconnect transitions safely, horizontal mirror check, clean stop under 2 seconds.
- `tests/test_system_adapters.py` — unavailable platform and permission-denied typed responses.
- `tests/test_api_and_websocket.py` — `/health` commit stamp & static check, Live Control refused when Accessibility denied, disallowed WebSocket origin rejected, invalid `run_shell` command rejected, synthetic session start/pause/stop lifecycle.

### Frontend (`tsc`, `vitest`, `vite build`)
```bash
cd frontend
npm run typecheck
npm run test -- --run
npm run build
```

## Manual Physical Checklist (MacBook Air Camera + macOS)

Run these with a real hand in front of the camera and record results separately from automated tests:

- [ ] Launch AirPilot from a clean clone following `README.md`.
- [ ] Select **Camera** source, grant Camera permission if prompted, verify live mirrored preview and 21-landmark overlay move naturally left/right.
- [ ] Verify the green MacBook camera indicator light turns **off** within 2 seconds of clicking **Stop**.
- [ ] Record measured FPS and latency with a real hand visible in Presenter Mode.
- [ ] Presenter Mode (Simulation): verify pointing moves reticle inside calibration zone, horizontal swipes trigger Previous/Next slide events without double firing, pinch triggers highlight pulse, open palm and fist stay neutral.
- [ ] Presenter Mode (Live Control): open Keynote/PowerPoint/Slides, opt into Live Control, confirm swipes advance/rewind slides cleanly and **Pause** (`Esc` / `⌘.`) stops events immediately.
- [ ] Desktop Mode (Live Control): verify cursor tracks fingertip smoothly, deliberate pinch clicks once without drifting or repeating while held, two-finger vertical movement scrolls smoothly.
- [ ] Revoke Camera permission and confirm distinct `Camera blocked` UI state with working `Open Camera Settings` button, while Replay and Synthetic remain usable.
- [ ] Revoke Accessibility permission and confirm Live Control toggle stays off with `Open Accessibility Settings` button.
