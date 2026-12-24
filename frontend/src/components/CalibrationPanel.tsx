import { Crosshair } from 'lucide-react';
import { CALIBRATION_PRESETS } from '../lib/labels';
import type { CalibrationZone } from '../types/protocol';

interface CalibrationPanelProps {
  calibration: CalibrationZone;
  pickMode: boolean;
  pickStep: 'first' | 'second';
  onTogglePickMode: () => void;
  onUpdateCalibration: (zone: CalibrationZone) => void;
}

function clampZone(zone: CalibrationZone): CalibrationZone {
  const x_min = Math.max(0, Math.min(0.45, Number(zone.x_min.toFixed(2))));
  const y_min = Math.max(0, Math.min(0.45, Number(zone.y_min.toFixed(2))));
  const x_max = Math.max(Math.max(0.55, x_min + 0.2), Math.min(1, Number(zone.x_max.toFixed(2))));
  const y_max = Math.max(Math.max(0.55, y_min + 0.2), Math.min(1, Number(zone.y_max.toFixed(2))));
  return { x_min, y_min, x_max, y_max };
}

function zonesMatch(a: CalibrationZone, b: CalibrationZone): boolean {
  return (
    Math.abs(a.x_min - b.x_min) < 0.015 &&
    Math.abs(a.y_min - b.y_min) < 0.015 &&
    Math.abs(a.x_max - b.x_max) < 0.015 &&
    Math.abs(a.y_max - b.y_max) < 0.015
  );
}

export function CalibrationPanel({
  calibration,
  pickMode,
  pickStep,
  onTogglePickMode,
  onUpdateCalibration,
}: CalibrationPanelProps) {
  const updateEdge = (key: keyof CalibrationZone, value: number) => {
    onUpdateCalibration(clampZone({ ...calibration, [key]: value }));
  };

  return (
    <section className="space-y-3" aria-label="Active zone calibration">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-[12px] font-medium text-[var(--ink-primary)]">Active zone</h2>
        <button
          type="button"
          onClick={onTogglePickMode}
          aria-pressed={pickMode}
          className={`inline-flex h-6 items-center gap-1 rounded-[3px] border px-2 text-[11px] font-medium transition-colors ${
            pickMode
              ? 'border-[var(--accent-signal)] bg-[var(--accent-signal)]/15 text-[var(--accent-signal)]'
              : 'border-[var(--rule-hairline)] bg-[var(--surface-stage)] text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'
          }`}
        >
          <Crosshair size={11} strokeWidth={1.6} aria-hidden="true" />
          <span>{pickMode ? 'Cancel' : 'Pick corners'}</span>
        </button>
      </div>

      {pickMode && (
        <p className="rounded-[4px] border border-[var(--accent-signal)]/40 bg-[var(--accent-signal)]/10 px-2.5 py-1.5 text-[11px] text-[var(--ink-primary)]">
          {pickStep === 'first'
            ? 'Click the top-left corner of your comfortable reach on the stage.'
            : 'Now click the opposite bottom-right corner on the stage.'}
        </p>
      )}

      <div className="grid grid-cols-3 gap-1">
        {CALIBRATION_PRESETS.map((preset) => {
          const active = zonesMatch(calibration, preset.zone);
          return (
            <button
              key={preset.id}
              type="button"
              onClick={() => onUpdateCalibration(preset.zone)}
              title={preset.hint}
              className={`h-7 rounded-[3px] border text-[11px] font-medium transition-colors ${
                active
                  ? 'border-[var(--accent-signal)]/60 bg-[var(--accent-signal)]/12 text-[var(--accent-signal)]'
                  : 'border-[var(--rule-hairline)] bg-[var(--surface-stage)] text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'
              }`}
            >
              {preset.label}
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-2 gap-x-3 gap-y-2 pt-1">
        <label className="block space-y-0.5">
          <span className="flex justify-between text-[11px] text-[var(--ink-muted)]">
            <span>Left</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {Math.round(calibration.x_min * 100)}%
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0}
            max={0.45}
            step={0.01}
            value={calibration.x_min}
            onChange={(e) => updateEdge('x_min', Number(e.target.value))}
          />
        </label>

        <label className="block space-y-0.5">
          <span className="flex justify-between text-[11px] text-[var(--ink-muted)]">
            <span>Right</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {Math.round(calibration.x_max * 100)}%
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0.55}
            max={1}
            step={0.01}
            value={calibration.x_max}
            onChange={(e) => updateEdge('x_max', Number(e.target.value))}
          />
        </label>

        <label className="block space-y-0.5">
          <span className="flex justify-between text-[11px] text-[var(--ink-muted)]">
            <span>Top</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {Math.round(calibration.y_min * 100)}%
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0}
            max={0.45}
            step={0.01}
            value={calibration.y_min}
            onChange={(e) => updateEdge('y_min', Number(e.target.value))}
          />
        </label>

        <label className="block space-y-0.5">
          <span className="flex justify-between text-[11px] text-[var(--ink-muted)]">
            <span>Bottom</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {Math.round(calibration.y_max * 100)}%
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0.55}
            max={1}
            step={0.01}
            value={calibration.y_max}
            onChange={(e) => updateEdge('y_max', Number(e.target.value))}
          />
        </label>
      </div>
    </section>
  );
}
