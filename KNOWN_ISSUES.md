# Known Issues & Unverified Paths

Tracked honestly as of initial build on macOS `27.0.1` (Apple M4).

## Open / Unverified Items (Require Human + Physical Camera)

| Item | Severity | Status | Human Action Needed |
| --- | --- | --- | --- |
| Live webcam capture + MediaPipe inference on a **real hand** | High | Not verified | Grant Camera permission to your launcher app and test live tracking with a real hand; record observed FPS. |
| Real slide key events (`Left`/`Right` arrow) in Keynote/Slides/PowerPoint | High | Not verified | Switch to Live Control in Presenter Mode and swipe with a real hand. |
| Real Desktop Mode cursor, pinch-click, and two-finger scroll | High | Not verified | Switch to Live Control in Desktop Mode and test cursor smoothness, single-click, and scrolling. |
| Physical MacBook camera indicator LED off on Stop | Medium | Not verified | Confirm the green LED extinguishes within 2 seconds of clicking Stop. |
| Bundled replay fixture provenance | Low | Known limitation | `backend/fixtures/replay_presenter_demo.json` is currently generated from anatomical synthetic poses (`provenance: synthetic_demo_fixture`). Replace with a real landmark-only recording via `scripts/record_replay.py` when convenient. |
| macOS Camera/Accessibility deep-link URLs on macOS 27.0.1 | Low | Not verified | Click `Open Camera Settings` / `Open Accessibility Settings` buttons once to confirm macOS 27.0.1 opens the exact Privacy panes. |
| `LIVE_STREAM` blank-frame benchmark vs real hand benchmark | Info | Partial | Measured `8.2 ms` (`IMAGE`) and `15/15` callbacks in `0.71 s` (`LIVE_STREAM`) on blank 640×480 frames. Real hand frames also run the landmark regression sub-model and should be re-measured live. |

## Deliberate Scope Exclusions (Not Bugs)

- Drag-and-drop is omitted from P0 to guarantee accidental dragging cannot happen.
- Global OS-wide hotkey is omitted from P0 (in-app `Esc` / `⌘.` requires no Input Monitoring permission).
- P1/P2 features (left/right hand toggle, custom gesture remapping, persisted session history, menu bar icon, login item, media/volume controls, notarized `.app` bundle) are deferred.
