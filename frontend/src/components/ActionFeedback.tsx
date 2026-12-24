import { ACTION_LABELS, ADAPTER_STATUS_LABELS, GESTURE_LABELS, formatTimestamp } from '../lib/labels';
import type { ActionEventRecord } from '../types/protocol';

interface ActionFeedbackProps {
  events: ActionEventRecord[];
}

export function ActionFeedback({ events }: ActionFeedbackProps) {
  return (
    <section
      className="flex h-full flex-col border-t border-[var(--rule-hairline)] bg-[var(--surface-panel)]"
      aria-label="Recent actions"
    >
      <div className="flex h-7 shrink-0 items-center justify-between border-b border-[var(--rule-hairline)] px-4">
        <span className="text-[11px] font-medium text-[var(--ink-muted)]">Recent actions</span>
        <span className="font-mono-tabular text-[11px] text-[var(--ink-muted)]">
          {events.length} {events.length === 1 ? 'event' : 'events'}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-1.5">
        {events.length === 0 ? (
          <div className="flex h-full items-center text-[12px] text-[var(--ink-muted)]">
            Actions appear here as gestures fire during an active session.
          </div>
        ) : (
          <ul className="space-y-1">
            {events.slice(0, 12).map((evt, idx) => {
              const isSim = evt.status === 'simulated';
              const isErr = evt.status === 'permission_denied' || evt.status === 'error';
              return (
                <li
                  key={`${evt.timestamp_ms}-${evt.action}-${idx}`}
                  className="flex items-center justify-between gap-3 py-0.5 text-[12px]"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <span className="font-mono-tabular shrink-0 text-[11px] text-[var(--ink-muted)]">
                      {formatTimestamp(evt.timestamp_ms)}
                    </span>
                    <span className="truncate text-[var(--ink-primary)]">
                      {GESTURE_LABELS[evt.gesture]}
                    </span>
                    <span className="text-[var(--ink-muted)]" aria-hidden="true">
                      /
                    </span>
                    <span className="truncate font-medium text-[var(--ink-primary)]">
                      {ACTION_LABELS[evt.action]}
                    </span>
                  </div>
                  <span
                    className={`shrink-0 rounded-[3px] px-1.5 py-0.5 text-[10px] font-medium ${
                      isErr
                        ? 'bg-[var(--accent-danger)]/15 text-[var(--accent-danger)]'
                        : isSim
                          ? 'bg-[var(--accent-sim)]/15 text-[var(--accent-sim)]'
                          : 'bg-[var(--accent-signal)]/15 text-[var(--accent-signal)]'
                    }`}
                  >
                    {ADAPTER_STATUS_LABELS[evt.status]}
                  </span>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </section>
  );
}
