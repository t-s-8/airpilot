# Known Issues & Verified Status

Updated after live MacBook Air (Apple M4, macOS `27.0.1`) hardware checks.

## Verified Physically on MacBook Air (Apple M4)

- Live camera capture (`30.0–30.1 fps`, `92/92` callbacks in 3 s test) and real-hand tracking (`5.6–9.2 ms` avg inference).
- Camera release on Stop (`0.04 s` in Python; green camera indicator LED turns off immediately).
- Real-hand gesture recognition (Point, Open palm, Pinch, Swipe, Two-finger scroll).
- Live Control (`kCGSessionEventTap`, clean arrow flags, 25 ms key hold) delivering `scroll` and `next_slide` events with `status: ok`.

## Remaining Limitations / Unverified Checks

| Item | Severity | Status | Detail / Action |
| --- | --- | --- | --- |
| Slide viewers without Play mode | Medium | Known behavior | `←` / `→` arrows require the presentation app focused in **Play / Slide Show mode**. Keynote Edit mode and Finder Quick Look expect `↑` / `↓` instead. |
| Two-finger scroll only in Desktop Mode | Info | By design | Neutral in Presenter Mode to avoid accidental scrolling while presenting. |
| Camera preflight reports `unknown` | Low | Known limitation | `pyobjc-framework-AVFoundation` is omitted to keep dependencies minimal; permission denial is caught when OpenCV opens the device. |
| Desktop pinch-click physical test | Low | Not separately confirmed | Automated router/FSM/adapter tests pass; physical pinch-click target check left to owner. |
| Bundled replay fixture provenance | Low | Known limitation | `backend/fixtures/replay_presenter_demo.json` is generated from anatomical synthetic poses (`provenance: synthetic_demo_fixture`). Record a real landmark-only clip with `scripts/record_replay.py` if desired. |
| macOS 27.0.1 Settings deep-link buttons | Low | Not verified | `Open Camera Settings` / `Open Accessibility Settings` buttons should be clicked once on macOS 27.0.1 to confirm exact pane navigation. |
| `coderabbit` CLI review | Info | Not installed | Manual adversarial review completed instead; `coderabbit` CLI was not present on host. |

## Deliberate Scope Exclusions (Not Bugs)

- Drag-and-drop is omitted from P0 to guarantee accidental dragging cannot happen.
- Global OS-wide hotkey is omitted from P0 (in-app `Esc` / `⌘.` requires no Input Monitoring permission).
- P1/P2 features (left/right hand toggle, custom gesture remapping, persisted session history, menu bar icon, login item, media/volume controls, notarized `.app` bundle) are deferred.
