# ADR 0002: Gesture Vocabulary, One Euro Filtering, and State Machine

- **Status:** Accepted
- **Date:** 2026-12-24

## Context

Hand-gesture controllers fail in two predictable ways: cursor jitter makes pointing exhausting, and single-frame threshold noise causes accidental double-clicks or unwanted slide flips.

## Decisions

### 1. Palm-size normalization
Every distance threshold is expressed as a ratio of **palm size** (`dist(wrist[0], middle_mcp[9])`, floored at `1e-4` to prevent division by zero). This makes pinch, swipe amplitude, and curl checks invariant to how close the hand sits to the camera.

### 2. Smoothing: One Euro Filter (per-axis)
Pointer coordinates `(x, y)` are smoothed using the adaptive **One Euro Filter** (`min_cutoff`, `beta`, `d_cutoff`):
- Slow hand movements receive heavy smoothing (low cutoff frequency) to eliminate webcam landmark jitter.
- Fast deliberate movements raise the cutoff frequency proportionally to speed, keeping lag low.
- Filter state resets cleanly whenever the hand leaves the frame so the cursor never snaps across the screen on re-entry.

Chosen over:
- Moving average: adds uniform lag during fast movements.
- Full Kalman filter: extra matrix tuning parameters with little gain over One Euro for 2D fingertip pointer trajectories.

### 3. Gesture vocabulary and entry/exit criteria

| Gesture | Primary geometry | Entry stability | Exit / Hysteresis | Default Action (Presenter) | Default Action (Desktop) |
| --- | --- | --- | --- | --- | --- |
| `POINT` | Index extended; middle, ring, pinky curled | 4 consecutive frames | Breaks after 3 frames or another gesture wins | Move on-screen pointer | Move cursor (calibrated) |
| `PINCH` | `dist(thumb_tip[4], index_tip[8]) / palm_size < 0.34` | 3 consecutive frames | Release threshold `> 0.44` (hysteresis gap `0.10`) | Confirm / pulse marker (no click unless enabled) | Single left click on press edge; re-arms only after release |
| `TWO_FINGER` | Index & middle extended; ring & pinky curled | 5 consecutive frames | Breaks after 3 frames | Secondary pause/neutral posture | Vertical scroll driven by delta Y from anchor |
| `OPEN_PALM` | Index, middle, ring, pinky all extended | 5 consecutive frames | Breaks after 3 frames | Neutral / idle pose (never toggles armed state) | Neutral / idle pose |
| `CLOSED_FIST` | All four non-thumb fingers curled | 5 consecutive frames | Breaks after 3 frames | Neutral / idle pose (never triggers emergency stop) | Neutral / idle pose |
| `SWIPE_LEFT` | Wrist/palm center moves `-Δx / palm_size >= 0.70` within `0.15s..0.60s`, dominated by horizontal motion (`|Δx| >= 1.6 * |Δy|`) | Single completed stroke | Global action cooldown `750 ms` + buffer cleared | Previous slide (`Left` arrow) | Back/none (disabled by default) |
| `SWIPE_RIGHT` | Wrist/palm center moves `+Δx / palm_size >= 0.70` within `0.15s..0.60s`, dominated by horizontal motion (`|Δx| >= 1.6 * |Δy|`) | Single completed stroke | Global action cooldown `750 ms` + buffer cleared | Next slide (`Right` arrow) | Forward/none (disabled by default) |

Note on mirroring: camera preview frames are horizontally mirrored (`cv2.flip(frame, 1)`) so moving the hand right moves the skeleton right. Swipe direction is evaluated in mirrored display coordinates: hand moving to the user's right produces positive `Δx` (`SWIPE_RIGHT` → Next slide).

### 4. Explicit State Machine (`GestureStateMachine`)
States: `DISARMED`, `IDLE`, `POINTING`, `PINCH_HELD`, `SCROLLING`, `COOLDOWN`.

Safety invariants enforced by the FSM:
- When session state is paused or hand is absent for `>= 250 ms`, FSM immediately drops to `IDLE` (or `DISARMED`), resets the One Euro Filter and swipe ring buffer, and emits zero new actions.
- `PINCH` emits at most **one** `click` intent on the rising transition `IDLE/POINTING -> PINCH_HELD`. Holding the pinch emits nothing further until the ratio exceeds the release threshold (`0.44`) for 2 consecutive frames.
- Pointer movement is suppressed during `PINCH_HELD` and `COOLDOWN` to prevent cursor drift while clicking.
- A completed swipe clears the position ring buffer immediately and enters `COOLDOWN` (`750 ms`), guaranteeing one movement never fires two swipes or a swipe + pinch in the same window.
- Entering `SCROLLING` (`TWO_FINGER`) records an anchor Y and emits smooth relative scroll deltas only while held; leaving resets the anchor.

## Consequences

Every classifier and state transition is pure Python over `LandmarkFrame` data and has deterministic unit tests using `SyntheticSource`.
