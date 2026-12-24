# AirPilot Architecture

## High-Level Data Flow

```text
LandmarkSource (CameraSource | ReplaySource | SyntheticSource)
        │  LandmarkFrame (21 normalized mirrored landmarks + timestamp_ms + fps)
        ▼
gesture_features.extract_features()
        │  GestureFeatures (palm-size-normalized pinch ratio, finger states, centers)
        ▼
gesture_recognizer.GestureRecognizer
        │  OneEuroFilter2D (for pointer), hysteresis pinch, swipe ring buffer,
        │  stability frame counts -> single GestureKind
        ▼
gesture_state_machine.GestureStateMachine
        │  Explicit states: DISARMED, IDLE, POINTING, PINCH_HELD, SCROLLING, COOLDOWN
        │  -> at most one GestureIntent per frame
        ▼
action_router.ActionRouter
        │  Checks armed==True, control_mode==LIVE, action enabled
        ├── SIMULATION -> AdapterResult(status="simulated") [NO OS calls]
        └── LIVE       -> MacOSQuartzAdapter (CGEventPost) -> typed AdapterResult
        ▼
AirPilotEngine -> WebSocketHub (/ws typed EventEnvelope v1) -> React Motion Instrument UI
CameraManager  -> MJPEG Stream (/preview.mjpg)              -> <img /> under <canvas /> overlay
```

## Module Responsibilities (Backend)

| Module | Ownership |
| --- | --- |
| `backend/config.py` | Repo paths, official model URL/SHA-256, loopback defaults, build commit stamping. |
| `backend/models.py` | Pydantic v2 contracts for frames, features, intents, settings, snapshots, WS events, and strict `ClientCommand` validation (`extra="forbid"`). |
| `backend/logging_config.py` | Privacy-safe structured logs (no image frames, secrets, or personal data). |
| `backend/settings_service.py` | Validated atomic JSON persistence at `~/Library/Application Support/AirPilot/settings.json`; always resets `control_mode` to `simulation` on boot. |
| `backend/camera_manager.py` | OpenCV AVFoundation lifecycle, horizontal mirroring, bounded JPEG preview frame buffer, distinct error states, clean shutdown `< 2s`. |
| `backend/hand_tracker.py` | Thread-safe MediaPipe 1.5.0 `HandLandmarker` (`LIVE_STREAM`, `num_hands=1`), bounded pending latency map, clean `close()`. |
| `backend/landmark_source.py` | `LandmarkSource` protocol plus `ReplaySource` and `SyntheticSource` (and anatomical `build_hand_pose` helper). |
| `backend/gesture_features.py` | Pure palm-size-normalized geometry (pinch ratio, palm center, 5 finger extension checks). |
| `backend/gesture_recognizer.py` | `OneEuroFilter2D`, pure static classifiers, pinch hysteresis (`0.34` enter / `0.44` exit), swipe stroke detector, temporal stability windows. |
| `backend/gesture_state_machine.py` | Explicit FSM enforcing arming, press-edge click lock, scroll anchor/deadzone, cooldowns, hand-absent resets, and calibrated pointer mapping. |
| `backend/system_adapters.py` | `SystemActionAdapter` protocol + `MacOSQuartzAdapter` returning `ok | permission_denied | unavailable | error` with zero retries. |
| `backend/action_router.py` | Single safety choke point enforcing Simulation Mode default, arming, and per-action enable flags. |
| `backend/engine.py` | Single state owner coordinating active source, tracker, recognizer, FSM, router, safety pause, and throttled event emission. |
| `backend/websocket_server.py` | Origin-checked loopback WebSocket hub with thread-safe event broadcasts. |
| `backend/main.py` | Thin FastAPI app factory: `/health`, `/preview.mjpg`, `/api/*`, `/ws`, static `frontend/dist` mounting with startup path logging. |

## State Ownership & Safety Invariants

- **Single source of truth:** `AirPilotEngine` owns runtime session state, camera state, gesture state, and settings mutations. The frontend displays engine snapshots and sends validated `ClientCommand` messages.
- **No direct OS control from UI:** Frontend never executes shell commands, AppleScript, or synthetic input.
- **Simulation default:** `SettingsService._load()` always restores `control_mode = "simulation"` on every launch, even if the user previously enabled Live Control.
- **Immediate safety pause:** Camera error, disconnect, permission denial, WebSocket failure, or clicking Pause / pressing `Esc` / `⌘.` transitions the session to `paused` and resets the FSM to `DISARMED`.
- **Loopback only:** Server binds exclusively to `127.0.0.1`. WebSocket validates the `Origin` header against loopback origins.
