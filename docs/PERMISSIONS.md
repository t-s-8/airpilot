# macOS Permissions & Environment Verification

## Measured Host Environment

| Property | Measured Value |
| --- | --- |
| macOS | `27.0.1` (`26A434`) |
| Architecture / Chip | `arm64` — **Apple M4** |
| System Python | `/opt/homebrew/bin/python3` (`3.14.6`, `arm64`) |
| Project Venv Python | `/opt/homebrew/opt/python@3.13/bin/python3.13` (`3.13.14`, `arm64`) via `uv 0.11.28` |
| Node / npm | `v26.8.1` / `11.19.0` |
| MediaPipe | `1.5.0` (native `py3-none-macosx_11_0_arm64` wheel) |
| Legacy `mp.solutions` | `False` (confirmed absent in `1.5.0`) |
| `mp.tasks.vision.HandLandmarker` | `True` (confirmed working in `IMAGE` and `LIVE_STREAM` modes) |
| MediaPipe Model SHA-256 | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |
| Measured Live Camera Performance | `30.0–30.1 fps` sustained (`92/92` callbacks), `5.6–9.2 ms` inference, `0.04 s` stop release (green LED verified off on Stop) |
| Measured Blank-Frame Latency | `IMAGE`: `8.2 ms`; `LIVE_STREAM`: `15/15` callbacks in `0.71 s` (XNNPACK CPU) |
| Camera Hardware | `MacBook Air Camera` (detected non-promptingly via `system_profiler SPCameraDataType`) |
| Responsible Process (current session) | `/Users/t_s_8/.gemini/bin/agy` (`TERM_PROGRAM=unset`) |

## Required Permissions

AirPilot requests **only two** macOS permissions:

| Capability | Permission | Settings Pane | Verified in Current Session |
| --- | --- | --- | --- |
| Camera capture | **Camera** | System Settings → Privacy & Security → Camera | **Granted & verified live** at `30.0–30.1 fps` on MacBook Air Camera (LED turns off on Stop). Note: `pyobjc-framework-AVFoundation` is not installed, so preflight reports `unknown` until `start()` opens the camera. |
| Live Control mouse, click, scroll, slide keys | **Accessibility** | System Settings → Privacy & Security → Accessibility | **Granted & verified live** (`AXIsProcessTrusted: True`, `CGPreflightPostEventAccess: True`; live `kCGSessionEventTap` `scroll` and `next_slide` delivered with `status: ok`). Re-check if launching from a different terminal/IDE. |

AirPilot does **not** require:
- **Input Monitoring** (in-app `Esc` / `⌘.` stop shortcut needs no OS permission; no global hotkey is promised).
- **Automation (Apple Events)** (uses Quartz `CGEventPost`, not `osascript`).
- **Screen Recording** (never captures screen pixels).

## Responsible Process Note

On macOS, TCC grants for Camera and Accessibility belong to the **responsible process** (Terminal, iTerm2, VS Code, or the launcher app), **not** to the `python3` binary inside `.venv`.
- A grant given to Terminal does not cover VS Code's integrated terminal.
- After granting Accessibility to a running terminal, restart that terminal process so the new trust bit takes effect.
- Homebrew Python upgrades can change binary paths under `/opt/homebrew/Cellar`, though grants attached to the outer terminal app normally persist.

## What AirPilot Does When a Permission Is Refused

- Never retries in a loop, never crashes, never shows a stack trace.
- **Camera refused:** Live stage shows the distinct `Camera blocked` state with one plain sentence and one button (`Open Camera Settings`) opening `x-apple.systempreferences:com.apple.preference.security?Privacy_Camera`. **Replay** and **Synthetic** sources remain completely usable.
- **Accessibility refused:** Live Control refuses to switch on, stays in `Simulation` mode, shows one plain sentence, and offers `Open Accessibility Settings` opening `x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility`.
- If a grant appears not to work, check (1) which responsible process launched AirPilot, and (2) whether that process was restarted after toggling permission, before investigating application code.

## Last-Resort Reset Note

Only as a last resort if TCC state is corrupted: `tccutil reset Camera <bundle-id>` clears that app's Camera grant so macOS prompts again on next launch. Do not run this casually.
