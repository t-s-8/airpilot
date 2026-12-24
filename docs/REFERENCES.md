# External References & Model Provenance

All AirPilot source code is an independent clean-room implementation. No code or visual assets were copied from the reference repositories below.

## Hand Tracking Model Asset

| Field | Value |
| --- | --- |
| Asset | `hand_landmarker.task` (float16, version 1) |
| Source URL | `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task` |
| Size | `7,819,105` bytes (~7.5 MB) |
| SHA-256 | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |
| Provider / License | Google MediaPipe Hand Landmarker (Apache-2.0) |
| Storage | Downloaded on setup by `scripts/download_model.py` into gitignored `models/hand_landmarker.task`. Not committed. |

## Design & Engineering References

### 1. Apple Human Interface Guidelines — Designing for macOS
- URL: https://developer.apple.com/design/human-interface-guidelines/designing-for-macos
- Learned: hierarchy through deference and clarity, predictable sidebar navigation, keyboard-first shortcuts, and native resize behavior without clipped controls.
- Applied: compact left rail, native macOS system typography (`-apple-system`, `SF Mono`) with zero external webfont requests, accessible focus outlines, and in-app keyboard pause shortcut (`Esc` / `⌘.`).

### 2. Raycast — Product & Interface Principles ("A fresh look and feel")
- URL: https://www.raycast.com/blog/a-fresh-look-and-feel
- Learned: speed through restrained surfaces, crisp 1px borders instead of heavy shadows, unified action bars, and high scanability for power-user tools.
- Applied: matte warm-graphite surfaces (`#181917`, `#20221F`), deep ink live stage (`#111210`), disciplined acid-lime active signal (`#C6E854`), and a persistent session safety bar.
- Not copied: Raycast's launcher layout, icons, branding, or command-palette UI.

### 3. Viral-Doshi/Gesture-Controlled-Virtual-Mouse
- URL: https://github.com/Viral-Doshi/Gesture-Controlled-Virtual-Mouse
- License: **GPL-3.0** (no code reused).
- Learned: using a neutral open-palm posture to halt active gestures cleanly.
- Not copied: Windows-only automation, voice assistant, glove tracker, and GPL-3.0 source.

### 4. jwojci/MouseCam
- URL: https://github.com/jwojci/MouseCam
- License: **NONE** reported by GitHub API (no code reused).
- Learned: decoupling camera capture/inference from the UI thread, using explicit state names (`IDLE`, `SCROLLING`), and exposing smoothing/sensitivity controls dynamically.
- Not copied: two-handed control scheme, Kalman filter matrix setup (replaced with lighter 2D One Euro Filter), or Tkinter UI.

### 5. Omkar-Kalamkar/Hand-Gesture-Presentation-System
- URL: https://github.com/Omkar-Kalamkar/Hand-Gesture-Presentation-System
- License: **NONE** reported by GitHub API (no code reused).
- Learned: hold-duration gating before slide transitions and clear non-technical error messages for missing cameras; confirming MediaPipe Tasks API (`HandLandmarker`) usage.
- Not copied: LibreOffice/PyMuPDF deck conversion pipeline, annotation drawing layer, or PyQt5 UI.

### 6. happyananya/Hand-Gesture-and-Facial-Movement-Controlled-Virtual-Mouse
- URL: https://github.com/happyananya/Hand-Gesture-and-Facial-Movement-Controlled-Virtual-Mouse
- License: GitHub API reports **NONE** (README contains an MIT badge without a LICENSE file; no code reused).
- Learned: jitter dampening and frame-count thresholds to reduce accidental triggers.
- Not copied: facial mesh tracking, dual-hand mapping, fist-as-drag (unsafe for accidental triggers), or Tkinter GUI.
