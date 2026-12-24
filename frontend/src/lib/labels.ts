import type {
  ActionKind,
  AdapterStatus,
  CalibrationZone,
  EnabledActions,
  FSMState,
  GestureKind,
  SourceKind,
  SyntheticScenario,
  VisualState,
} from '../types/protocol';

export const GESTURE_LABELS: Record<GestureKind, string> = {
  none: 'No gesture',
  point: 'Point',
  pinch: 'Pinch',
  open_palm: 'Open palm',
  closed_fist: 'Closed fist',
  two_finger: 'Two fingers',
  swipe_left: 'Swipe left',
  swipe_right: 'Swipe right',
};

export const ACTION_LABELS: Record<ActionKind, string> = {
  none: 'Idle',
  pointer_move: 'Move pointer',
  previous_slide: 'Previous slide',
  next_slide: 'Next slide',
  click: 'Click',
  scroll: 'Scroll',
  pulse: 'Highlight',
};

export const FSM_LABELS: Record<FSMState, string> = {
  disarmed: 'Disarmed',
  idle: 'Ready',
  pointing: 'Pointing',
  pinch_held: 'Pinch held',
  scrolling: 'Scrolling',
  cooldown: 'Cooling down',
};

export const SOURCE_LABELS: Record<SourceKind, string> = {
  camera: 'Camera',
  replay: 'Replay',
  synthetic: 'Synthetic',
};

export const SOURCE_DESCRIPTIONS: Record<SourceKind, string> = {
  camera: 'Live camera input',
  replay: 'Recorded hand clip',
  synthetic: 'Simulated test hand',
};

export const SYNTHETIC_SCENARIO_LABELS: Record<SyntheticScenario, string> = {
  presenter_cycle: 'Presenter cycle',
  desktop_cycle: 'Desktop cycle',
  jittery_pinch: 'Jittery pinch',
  no_hand: 'No hand',
};

export const ADAPTER_STATUS_LABELS: Record<AdapterStatus, string> = {
  ok: 'Live',
  simulated: 'Sim',
  permission_denied: 'Blocked',
  unavailable: 'Unavailable',
  error: 'Error',
};

export interface VisualStateMeta {
  label: string;
  headline: string;
  detail: string;
}

export const VISUAL_STATE_META: Record<VisualState, VisualStateMeta> = {
  loading: {
    label: 'Starting',
    headline: 'Preparing tracking input',
    detail: 'Connecting to the selected source and warming up gesture recognition.',
  },
  camera_blocked: {
    label: 'Blocked',
    headline: 'Camera access needed',
    detail: 'Allow camera access in System Settings, then start again.',
  },
  no_hand: {
    label: 'Waiting for hand',
    headline: 'Place one hand in the frame',
    detail: 'Hold your hand inside the outlined active zone with fingers clearly visible.',
  },
  paused: {
    label: 'Paused',
    headline: 'Tracking is paused',
    detail: 'No pointer, slide, or click actions will fire while paused.',
  },
  armed: {
    label: 'Ready',
    headline: 'Hand detected and ready',
    detail: 'Start the session to begin tracking gestures.',
  },
  simulation: {
    label: 'Simulation',
    headline: 'Simulation active',
    detail: 'Gestures are tracked and logged without touching your cursor or slides.',
  },
  live: {
    label: 'Live Control',
    headline: 'Live control active',
    detail: 'Gestures now send pointer, slide, scroll, and click actions. Press Esc to pause.',
  },
  reconnecting: {
    label: 'Reconnecting',
    headline: 'Connection interrupted',
    detail: 'Control paused automatically while reconnecting to the local helper.',
  },
  error: {
    label: 'Unavailable',
    headline: 'Input source unavailable',
    detail: 'Check that your camera is free and connected, or switch to Replay or Synthetic.',
  },
};

export interface CalibrationPreset {
  id: 'comfortable' | 'wide' | 'compact';
  label: string;
  hint: string;
  zone: CalibrationZone;
}

export const CALIBRATION_PRESETS: CalibrationPreset[] = [
  {
    id: 'compact',
    label: 'Compact',
    hint: 'Small wrist motion',
    zone: { x_min: 0.28, y_min: 0.26, x_max: 0.72, y_max: 0.74 },
  },
  {
    id: 'comfortable',
    label: 'Comfortable',
    hint: 'Balanced reach',
    zone: { x_min: 0.18, y_min: 0.18, x_max: 0.82, y_max: 0.82 },
  },
  {
    id: 'wide',
    label: 'Wide',
    hint: 'Full arm sweep',
    zone: { x_min: 0.08, y_min: 0.1, x_max: 0.92, y_max: 0.9 },
  },
];

export interface GestureMappingItem {
  actionKey: keyof EnabledActions;
  gesture: GestureKind;
  gestureLabel: string;
  actionLabel: string;
  modeScope: 'Both' | 'Presenter' | 'Desktop';
  note: string;
}

export const GESTURE_MAPPING_ITEMS: GestureMappingItem[] = [
  {
    actionKey: 'pointer_move',
    gesture: 'point',
    gestureLabel: 'Point',
    actionLabel: 'Move pointer',
    modeScope: 'Both',
    note: 'Index finger extended guides the cursor or laser dot.',
  },
  {
    actionKey: 'click',
    gesture: 'pinch',
    gestureLabel: 'Pinch',
    actionLabel: 'Click',
    modeScope: 'Desktop',
    note: 'Thumb and index touch once to click.',
  },
  {
    actionKey: 'next_slide',
    gesture: 'swipe_right',
    gestureLabel: 'Swipe right',
    actionLabel: 'Next slide',
    modeScope: 'Presenter',
    note: 'Quick lateral hand sweep advances forward.',
  },
  {
    actionKey: 'previous_slide',
    gesture: 'swipe_left',
    gestureLabel: 'Swipe left',
    actionLabel: 'Previous slide',
    modeScope: 'Presenter',
    note: 'Quick lateral sweep returns to the previous slide.',
  },
  {
    actionKey: 'scroll',
    gesture: 'two_finger',
    gestureLabel: 'Two fingers',
    actionLabel: 'Scroll',
    modeScope: 'Desktop',
    note: 'Raise index and middle fingers, then move vertically.',
  },
  {
    actionKey: 'pulse',
    gesture: 'pinch',
    gestureLabel: 'Pinch',
    actionLabel: 'Highlight',
    modeScope: 'Presenter',
    note: 'Thumb and index touch once to pulse a quiet focus ring.',
  },
];

const PLUMBING_PATTERNS = [
  /mediapipe/i,
  /opencv/i,
  /fastapi/i,
  /pydantic/i,
  /quartz/i,
  /websocket/i,
  /localhost/i,
  /127\.0\.0\.1/,
  /:\d{4,5}/,
  /\.task\b/i,
  /\.py\b/i,
  /\/Users\//,
  /\/tmp\//,
  /\bjson\b/i,
];

/**
 * Ensure user-visible status/error text never leaks file paths, vendor names, or raw codes.
 */
export function sanitizeUserMessage(raw: string | null | undefined, fallback: string): string {
  if (!raw || !raw.trim()) return fallback;
  const trimmed = raw.trim();
  if (PLUMBING_PATTERNS.some((re) => re.test(trimmed))) {
    if (/permission|access|denied/i.test(trimmed)) {
      return 'Allow access in System Settings, then try again.';
    }
    if (/model|missing/i.test(trimmed)) {
      return 'Hand tracking data is missing. Switch to Replay or Synthetic, or restore the local tracking file.';
    }
    return fallback;
  }
  return trimmed;
}

export function formatTimestamp(tsMs: number): string {
  const date = new Date(tsMs);
  if (Number.isNaN(date.getTime())) return '--:--:--';
  return date.toLocaleTimeString([], {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

export function shortCommit(commit: string): string {
  if (!commit || commit === 'unknown') return 'local';
  return commit.slice(0, 7);
}
