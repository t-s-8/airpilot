import { FSM_LABELS, GESTURE_LABELS } from '../lib/labels';
import type { FSMState, FingerStates, GestureKind } from '../types/protocol';

interface GestureStatusProps {
  gesture: GestureKind;
  fsmState: FSMState;
  handDetected: boolean;
  fingers: FingerStates | null;
  pinchRatio: number | null;
  cooldownRemainingMs: number;
  cooldownMaxMs: number;
}

const FINGER_ITEMS: ReadonlyArray<{ key: keyof FingerStates; short: string; name: string }> = [
  { key: 'thumb', short: 'T', name: 'Thumb' },
  { key: 'index', short: 'I', name: 'Index' },
  { key: 'middle', short: 'M', name: 'Middle' },
  { key: 'ring', short: 'R', name: 'Ring' },
  { key: 'pinky', short: 'P', name: 'Pinky' },
];

export function GestureStatus({
  gesture,
  fsmState,
  handDetected,
  fingers,
  pinchRatio,
  cooldownRemainingMs,
  cooldownMaxMs,
}: GestureStatusProps) {
  const normalizedPinch =
    pinchRatio === null ? 0 : Math.max(0, Math.min(1, 1 - (pinchRatio - 0.18) / 0.85));
  const pinchTriggered = pinchRatio !== null && pinchRatio <= 0.38;
  const cooldownPct =
    cooldownMaxMs > 0
      ? Math.max(0, Math.min(100, (cooldownRemainingMs / cooldownMaxMs) * 100))
      : 0;

  return (
    <section className="space-y-3 border-b border-[var(--rule-hairline)] pb-4" aria-label="Live gesture readout">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-[11px] text-[var(--ink-muted)]">Detected gesture</div>
          <div
            className={`mt-0.5 text-[18px] font-semibold tracking-tight ${
              handDetected && gesture !== 'none'
                ? 'text-[var(--ink-primary)]'
                : 'text-[var(--ink-muted)]'
            }`}
          >
            {handDetected ? GESTURE_LABELS[gesture] : 'No hand'}
          </div>
        </div>
        <span className="mt-1 rounded-[3px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)] px-2 py-0.5 text-[11px] text-[var(--ink-muted)]">
          {FSM_LABELS[fsmState]}
        </span>
      </div>

      {/* 5-finger posture dots */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-[11px] text-[var(--ink-muted)]">
          <span>Finger posture</span>
          <span>{handDetected ? 'Tracking' : 'Waiting'}</span>
        </div>
        <div className="grid grid-cols-5 gap-1.5">
          {FINGER_ITEMS.map(({ key, short, name }) => {
            const raised = handDetected && Boolean(fingers?.[key]);
            return (
              <div
                key={key}
                title={`${name}: ${raised ? 'extended' : 'curled'}`}
                className={`flex h-9 flex-col items-center justify-center rounded-[4px] border ${
                  raised
                    ? 'border-[var(--accent-signal)]/70 bg-[var(--accent-signal)]/15 text-[var(--accent-signal)]'
                    : 'border-[var(--rule-hairline)] bg-[var(--surface-stage)] text-[var(--ink-muted)]'
                }`}
              >
                <span
                  className={`mb-1 h-1.5 w-1.5 rounded-full ${
                    raised ? 'bg-[var(--accent-signal)]' : 'bg-[var(--rule-hairline)]'
                  }`}
                />
                <span className="font-mono-tabular text-[10px] leading-none">{short}</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Pinch closeness meter */}
      <div className="space-y-1">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-[var(--ink-muted)]">Pinch closeness</span>
          <span className="font-mono-tabular text-[var(--ink-primary)]">
            {handDetected && pinchRatio !== null ? pinchRatio.toFixed(2) : '—'}
          </span>
        </div>
        <div className="h-1.5 w-full overflow-hidden rounded-[2px] bg-[var(--surface-stage)] ring-1 ring-inset ring-[var(--rule-hairline)]">
          <div
            className="h-full"
            style={{
              width: `${handDetected ? Math.round(normalizedPinch * 100) : 0}%`,
              backgroundColor: pinchTriggered ? 'var(--accent-signal)' : 'var(--ink-muted)',
            }}
          />
        </div>
      </div>

      {/* Cooldown progress bar */}
      <div className="space-y-1">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-[var(--ink-muted)]">Action cooldown</span>
          <span className="font-mono-tabular text-[var(--ink-primary)]">
            {cooldownRemainingMs > 0 ? `${cooldownRemainingMs} ms` : 'Ready'}
          </span>
        </div>
        <div className="h-1.5 w-full overflow-hidden rounded-[2px] bg-[var(--surface-stage)] ring-1 ring-inset ring-[var(--rule-hairline)]">
          <div
            className="h-full bg-[var(--accent-sim)]"
            style={{ width: `${Math.round(cooldownPct)}%` }}
          />
        </div>
      </div>
    </section>
  );
}
