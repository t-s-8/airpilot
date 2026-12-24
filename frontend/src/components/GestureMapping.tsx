import { GESTURE_MAPPING_ITEMS } from '../lib/labels';
import type { EnabledActions, GestureKind } from '../types/protocol';

interface GestureMappingProps {
  enabledActions: EnabledActions;
  activeGesture: GestureKind;
  onToggleAction: (key: keyof EnabledActions, nextValue: boolean) => void;
}

export function GestureMapping({
  enabledActions,
  activeGesture,
  onToggleAction,
}: GestureMappingProps) {
  return (
    <section className="space-y-3" aria-label="Gesture mapping">
      <div>
        <h2 className="text-[12px] font-medium text-[var(--ink-primary)]">Gesture actions</h2>
        <p className="mt-0.5 text-[11px] text-[var(--ink-muted)]">
          Enable or disable individual actions without changing your mode.
        </p>
      </div>

      <div className="divide-y divide-[var(--rule-hairline)] border-y border-[var(--rule-hairline)]">
        {GESTURE_MAPPING_ITEMS.map((item) => {
          const checked = enabledActions[item.actionKey];
          const isMatched = activeGesture === item.gesture;
          return (
            <div
              key={item.actionKey}
              className={`flex items-start justify-between gap-3 py-2.5 transition-colors ${
                isMatched ? 'bg-[var(--accent-signal)]/6 px-2 -mx-2 rounded-[3px]' : ''
              }`}
            >
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="text-[12px] font-medium text-[var(--ink-primary)]">
                    {item.actionLabel}
                  </span>
                  <span className="rounded-[2px] border border-[var(--rule-hairline)] px-1 py-px text-[10px] text-[var(--ink-muted)]">
                    {item.modeScope}
                  </span>
                </div>
                <div className="mt-0.5 text-[11px] text-[var(--ink-muted)]">
                  <span className={isMatched ? 'text-[var(--accent-signal)]' : ''}>
                    {item.gestureLabel}
                  </span>
                  <span> — {item.note}</span>
                </div>
              </div>

              <button
                type="button"
                role="switch"
                aria-checked={checked}
                aria-label={`Toggle ${item.actionLabel}`}
                onClick={() => onToggleAction(item.actionKey, !checked)}
                className={`relative mt-0.5 h-5 w-9 shrink-0 rounded-full border transition-colors ${
                  checked
                    ? 'border-[var(--accent-signal)]/70 bg-[var(--accent-signal)]/25'
                    : 'border-[var(--rule-hairline)] bg-[var(--surface-stage)]'
                }`}
              >
                <span
                  className={`block h-3.5 w-3.5 rounded-full transition-transform ${
                    checked
                      ? 'translate-x-[17px] bg-[var(--accent-signal)]'
                      : 'translate-x-[2px] bg-[var(--ink-muted)]'
                  }`}
                />
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}
