import { Pause, Play, Square } from 'lucide-react';
import type { CameraState, SessionState } from '../types/protocol';

interface SessionControlsProps {
  sessionState: SessionState;
  cameraState: CameraState;
  onStart: () => void;
  onPause: () => void;
  onResume: () => void;
  onStop: () => void;
}

export function SessionControls({
  sessionState,
  cameraState,
  onStart,
  onPause,
  onResume,
  onStop,
}: SessionControlsProps) {
  const isRunning = sessionState === 'running';
  const isPaused = sessionState === 'paused';
  const sourceActive = cameraState === 'running';

  return (
    <div className="flex items-center gap-2" role="group" aria-label="Session controls">
      {isRunning ? (
        <button
          type="button"
          onClick={onPause}
          className="inline-flex h-8 items-center gap-1.5 rounded-[4px] border border-[var(--rule-hairline)] bg-[var(--surface-panel)] px-3 text-[12px] font-medium text-[var(--ink-primary)] transition-colors hover:border-[var(--ink-muted)] hover:bg-[#272A25]"
          aria-keyshortcuts="Escape Meta+. Control+."
        >
          <Pause size={13} strokeWidth={1.7} aria-hidden="true" />
          <span>Pause</span>
          <span className="font-mono-tabular ml-1 hidden text-[10px] text-[var(--ink-muted)] sm:inline">
            Esc
          </span>
        </button>
      ) : isPaused && sourceActive ? (
        <button
          type="button"
          onClick={onResume}
          className="inline-flex h-8 items-center gap-1.5 rounded-[4px] bg-[var(--accent-signal)] px-3 text-[12px] font-semibold text-[#111210] transition-opacity hover:opacity-90"
        >
          <Play size={13} strokeWidth={1.8} aria-hidden="true" />
          <span>Resume</span>
        </button>
      ) : (
        <button
          type="button"
          onClick={onStart}
          className="inline-flex h-8 items-center gap-1.5 rounded-[4px] bg-[var(--accent-signal)] px-3 text-[12px] font-semibold text-[#111210] transition-opacity hover:opacity-90"
        >
          <Play size={13} strokeWidth={1.8} aria-hidden="true" />
          <span>Start</span>
        </button>
      )}

      {(isRunning || isPaused || sourceActive) && (
        <button
          type="button"
          onClick={onStop}
          className="inline-flex h-8 items-center gap-1.5 rounded-[4px] border border-[var(--rule-hairline)] bg-transparent px-2.5 text-[12px] text-[var(--ink-muted)] transition-colors hover:border-[var(--accent-danger)] hover:text-[var(--ink-primary)]"
          title="Stop tracking (⌘.)"
          aria-label="Stop session"
        >
          <Square size={12} strokeWidth={1.7} aria-hidden="true" />
          <span className="hidden sm:inline">Stop</span>
        </button>
      )}
    </div>
  );
}
