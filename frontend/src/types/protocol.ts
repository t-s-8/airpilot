/**
 * TypeScript mirrors of AirPilot backend data contracts (backend/models.py).
 */

export type AppMode = 'presenter' | 'desktop';
export type ControlMode = 'simulation' | 'live';
export type SourceKind = 'camera' | 'replay' | 'synthetic';

export type CameraState =
  | 'stopped'
  | 'starting'
  | 'running'
  | 'permission_denied'
  | 'busy'
  | 'disconnected'
  | 'missing_model'
  | 'error';

export type SessionState = 'idle' | 'running' | 'paused' | 'error';

export type VisualState =
  | 'loading'
  | 'camera_blocked'
  | 'no_hand'
  | 'paused'
  | 'armed'
  | 'simulation'
  | 'live'
  | 'reconnecting'
  | 'error';

export type GestureKind =
  | 'none'
  | 'point'
  | 'pinch'
  | 'open_palm'
  | 'closed_fist'
  | 'two_finger'
  | 'swipe_left'
  | 'swipe_right';

export type FSMState =
  | 'disarmed'
  | 'idle'
  | 'pointing'
  | 'pinch_held'
  | 'scrolling'
  | 'cooldown';

export type ActionKind =
  | 'none'
  | 'pointer_move'
  | 'previous_slide'
  | 'next_slide'
  | 'click'
  | 'scroll'
  | 'pulse';

export type AdapterStatus =
  | 'ok'
  | 'simulated'
  | 'permission_denied'
  | 'unavailable'
  | 'error';

export type NavSection = 'presenter' | 'desktop' | 'gestures' | 'settings';

export type SyntheticScenario =
  | 'presenter_cycle'
  | 'desktop_cycle'
  | 'jittery_pinch'
  | 'no_hand';

export interface LandmarkPoint {
  x: number;
  y: number;
  z?: number;
}

export interface CalibrationZone {
  x_min: number;
  y_min: number;
  x_max: number;
  y_max: number;
}

export interface EnabledActions {
  pointer_move: boolean;
  previous_slide: boolean;
  next_slide: boolean;
  click: boolean;
  scroll: boolean;
  pulse: boolean;
}

export interface AirPilotSettings {
  app_mode: AppMode;
  control_mode: ControlMode;
  source: SourceKind;
  cursor_sensitivity: number;
  smoothing_min_cutoff: number;
  smoothing_beta: number;
  scroll_sensitivity: number;
  cooldown_ms: number;
  calibration: CalibrationZone;
  enabled_actions: EnabledActions;
  show_landmarks: boolean;
  show_calibration_zone: boolean;
}

export interface SettingsPatch {
  app_mode?: AppMode;
  control_mode?: ControlMode;
  source?: SourceKind;
  cursor_sensitivity?: number;
  smoothing_min_cutoff?: number;
  smoothing_beta?: number;
  scroll_sensitivity?: number;
  cooldown_ms?: number;
  calibration?: CalibrationZone;
  enabled_actions?: EnabledActions;
  show_landmarks?: boolean;
  show_calibration_zone?: boolean;
}

export interface FingerStates {
  thumb: boolean;
  index: boolean;
  middle: boolean;
  ring: boolean;
  pinky: boolean;
}

export interface PermissionStatus {
  camera: 'unknown' | 'granted' | 'denied';
  accessibility: 'unknown' | 'granted' | 'denied';
  responsible_process: string;
}

export interface EngineSnapshot {
  commit: string;
  app_mode: AppMode;
  control_mode: ControlMode;
  source: SourceKind;
  camera_state: CameraState;
  session_state: SessionState;
  visual_state: VisualState;
  fsm_state: FSMState;
  gesture: GestureKind;
  hand_detected: boolean;
  fps: number;
  inference_ms: number;
  latency_ms: number;
  cooldown_remaining_ms: number;
  permissions: PermissionStatus;
  camera_message: string;
  error_message: string | null;
  error_action_pane: 'camera' | 'accessibility' | null;
  settings: AirPilotSettings;
  static_dir: string;
  replay_name: string;
  synthetic_scenario: string;
}

export interface ActionEventRecord {
  timestamp_ms: number;
  gesture: GestureKind;
  action: ActionKind;
  status: AdapterStatus;
  message: string;
  source: SourceKind;
}

export interface LandmarkStreamFrame {
  source: SourceKind;
  hand_detected: boolean;
  landmarks: LandmarkPoint[];
  pointer: { x: number; y: number } | null;
  fingers: FingerStates | null;
  pinch_ratio: number | null;
  fps: number;
  inference_ms: number;
  latency_ms: number;
  fsm_state: FSMState;
  gesture: GestureKind;
  cooldown_remaining_ms: number;
}

export type EventType =
  | 'connection_status'
  | 'camera_status'
  | 'tracking_status'
  | 'landmark_frame'
  | 'gesture_detected'
  | 'action_executed'
  | 'session_state'
  | 'settings_updated'
  | 'error';

export interface EventEnvelope<T = Record<string, unknown>> {
  version: 1;
  type: EventType;
  timestamp_ms: number;
  payload: T;
}

export type CommandName =
  | 'start_camera'
  | 'stop_camera'
  | 'start_session'
  | 'pause_session'
  | 'resume_session'
  | 'stop_session'
  | 'emergency_pause'
  | 'set_source'
  | 'set_synthetic_scenario'
  | 'update_settings'
  | 'open_permission_pane'
  | 'request_snapshot';

export interface ClientCommand {
  command: CommandName;
  params: Record<string, unknown>;
}

export type ConnectionState = 'connecting' | 'connected' | 'reconnecting' | 'disconnected';

export const DEFAULT_SETTINGS: AirPilotSettings = {
  app_mode: 'presenter',
  control_mode: 'simulation',
  source: 'camera',
  cursor_sensitivity: 1.15,
  smoothing_min_cutoff: 1.35,
  smoothing_beta: 0.08,
  scroll_sensitivity: 1.0,
  cooldown_ms: 750,
  calibration: {
    x_min: 0.18,
    y_min: 0.18,
    x_max: 0.82,
    y_max: 0.82,
  },
  enabled_actions: {
    pointer_move: true,
    previous_slide: true,
    next_slide: true,
    click: true,
    scroll: true,
    pulse: true,
  },
  show_landmarks: true,
  show_calibration_zone: true,
};

export const INITIAL_SNAPSHOT: EngineSnapshot = {
  commit: 'local',
  app_mode: 'presenter',
  control_mode: 'simulation',
  source: 'camera',
  camera_state: 'stopped',
  session_state: 'idle',
  visual_state: 'loading',
  fsm_state: 'disarmed',
  gesture: 'none',
  hand_detected: false,
  fps: 0,
  inference_ms: 0,
  latency_ms: 0,
  cooldown_remaining_ms: 0,
  permissions: {
    camera: 'unknown',
    accessibility: 'unknown',
    responsible_process: 'Unknown',
  },
  camera_message: 'Camera is stopped. Start a session when ready.',
  error_message: null,
  error_action_pane: null,
  settings: DEFAULT_SETTINGS,
  static_dir: '',
  replay_name: '',
  synthetic_scenario: 'presenter_cycle',
};
