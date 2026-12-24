import { ShieldCheck, Zap } from 'lucide-react';
import type { ControlMode } from '../types/protocol';

interface ModeSelectorProps {
  controlMode: ControlMode;
  accessibilityGranted: boolean;
  onChangeMode: (mode: ControlMode) => void;
  onOpenAccessibility: () => void;
}

export function ModeSelector({
  controlMode,
  accessibilityGranted,
  onChangeMode,
  onOpenAccessibility,
}: ModeSelectorProps) {
  const isLive = controlMode === 'live';

  return (
    <section className="space-y-2.5 border-b border-[var(--rule-hairline)] pb-4">
      <div className="flex items-baseline justify-between">
        <h2 className="text-[12px] font-medium text-[var(--ink-primary)]">Output mode</h2>
        <span className="text-[11px] text-[var(--ink-muted)]">
          {isLive ? 'Sends system input' : 'Dry run'}
        </span>
      </div>

      <div
        className="grid grid-cols-2 gap-1 rounded-[4px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)] p-1"
        role="radiogroup"
        aria-label="Output mode"
      >
        <button
          type="button"
          role="radio"
          aria-checked={!isLive}
          onClick={() => onChangeMode('simulation')}
          className={`flex h-8 items-center justify-center gap-1.5 rounded-[3px] text-[12px] font-medium transition-colors ${
            !isLive
              ? 'bg-[var(--accent-sim)]/20 text-[var(--accent-sim)] ring-1 ring-inset ring-[var(--accent-sim)]/50'
              : 'text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'
          }`}
        >
          <ShieldCheck size={13} strokeWidth={1.6} aria-hidden="true" />
          <span>Simulation</span>
        </button>

        <button
          type="button"
          role="radio"
          aria-checked={isLive}
          onClick={() => onChangeMode('live')}
          className={`flex h-8 items-center justify-center gap-1.5 rounded-[3px] text-[12px] font-medium transition-colors ${
            isLive
              ? 'bg-[var(--accent-danger)]/20 text-[var(--accent-danger)] ring-1 ring-inset ring-[var(--accent-danger)]/60'
              : 'text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'
          }`}
        >
          <Zap size={13} strokeWidth={1.6} aria-hidden="true" />
          <span>Live Control</span>
        </button>
      </div>

      <p className="text-[11px] leading-relaxed text-[var(--ink-muted)]">
        {isLive
          ? 'Gestures control your cursor, scroll, clicks, and slides. Press Esc any time to pause.'
          : 'Practice safely. Gestures are recognized and logged without moving your cursor or changing slides.'}
      </p>

      {!accessibilityGranted && (
        <button
          type="button"
          onClick={onOpenAccessibility}
          className="text-[11px] font-medium text-[var(--accent-sim)] underline decoration-[var(--accent-sim)]/40 underline-offset-2 transition-colors hover:text-[var(--ink-primary)]"
        >
          Open Accessibility Settings
        </button>
      )}
    </section>
  );
}
