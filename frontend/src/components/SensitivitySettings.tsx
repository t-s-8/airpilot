import { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { shortCommit } from '../lib/labels';
import type { AirPilotSettings, ConnectionState, SettingsPatch } from '../types/protocol';

interface SensitivitySettingsProps {
  settings: AirPilotSettings;
  commit: string;
  fps: number;
  inferenceMs: number;
  latencyMs: number;
  connectionState: ConnectionState;
  onUpdateSettings: (patch: SettingsPatch) => void;
}

const CONNECTION_LABELS: Record<ConnectionState, string> = {
  connecting: 'Connecting',
  connected: 'Connected',
  reconnecting: 'Reconnecting',
  disconnected: 'Disconnected',
};

export function SensitivitySettings({
  settings,
  commit,
  fps,
  inferenceMs,
  latencyMs,
  connectionState,
  onUpdateSettings,
}: SensitivitySettingsProps) {
  const [diagnosticsOpen, setDiagnosticsOpen] = useState(false);

  return (
    <section className="space-y-4" aria-label="Tracking settings">
      <div className="space-y-3">
        <h2 className="text-[12px] font-medium text-[var(--ink-primary)]">Motion tuning</h2>

        <label className="block space-y-1">
          <span className="flex justify-between text-[11px]">
            <span className="text-[var(--ink-muted)]">Cursor sensitivity</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {settings.cursor_sensitivity.toFixed(2)}x
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0.4}
            max={2.5}
            step={0.05}
            value={settings.cursor_sensitivity}
            onChange={(e) => onUpdateSettings({ cursor_sensitivity: Number(e.target.value) })}
          />
        </label>

        <label className="block space-y-1">
          <span className="flex justify-between text-[11px]">
            <span className="text-[var(--ink-muted)]">Pointer responsiveness</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {settings.smoothing_min_cutoff.toFixed(2)}
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0.3}
            max={5.0}
            step={0.05}
            value={settings.smoothing_min_cutoff}
            onChange={(e) => onUpdateSettings({ smoothing_min_cutoff: Number(e.target.value) })}
          />
        </label>

        <label className="block space-y-1">
          <span className="flex justify-between text-[11px]">
            <span className="text-[var(--ink-muted)]">Scroll sensitivity</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {settings.scroll_sensitivity.toFixed(2)}x
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={0.25}
            max={3.0}
            step={0.05}
            value={settings.scroll_sensitivity}
            onChange={(e) => onUpdateSettings({ scroll_sensitivity: Number(e.target.value) })}
          />
        </label>

        <label className="block space-y-1">
          <span className="flex justify-between text-[11px]">
            <span className="text-[var(--ink-muted)]">Action cooldown</span>
            <span className="font-mono-tabular text-[var(--ink-primary)]">
              {settings.cooldown_ms} ms
            </span>
          </span>
          <input
            type="range"
            className="instrument-slider"
            min={250}
            max={2000}
            step={50}
            value={settings.cooldown_ms}
            onChange={(e) => onUpdateSettings({ cooldown_ms: Number(e.target.value) })}
          />
        </label>
      </div>

      <div className="space-y-2 border-t border-[var(--rule-hairline)] pt-3.5">
        <h3 className="text-[12px] font-medium text-[var(--ink-primary)]">Display</h3>

        <div className="flex items-center justify-between py-1">
          <span className="text-[12px] text-[var(--ink-muted)]">Hand skeleton overlay</span>
          <button
            type="button"
            role="switch"
            aria-checked={settings.show_landmarks}
            aria-label="Toggle hand skeleton overlay"
            onClick={() => onUpdateSettings({ show_landmarks: !settings.show_landmarks })}
            className={`relative h-5 w-9 rounded-full border transition-colors ${
              settings.show_landmarks
                ? 'border-[var(--accent-signal)]/70 bg-[var(--accent-signal)]/25'
                : 'border-[var(--rule-hairline)] bg-[var(--surface-stage)]'
            }`}
          >
            <span
              className={`block h-3.5 w-3.5 rounded-full transition-transform ${
                settings.show_landmarks
                  ? 'translate-x-[17px] bg-[var(--accent-signal)]'
                  : 'translate-x-[2px] bg-[var(--ink-muted)]'
              }`}
            />
          </button>
        </div>

        <div className="flex items-center justify-between py-1">
          <span className="text-[12px] text-[var(--ink-muted)]">Active zone outline</span>
          <button
            type="button"
            role="switch"
            aria-checked={settings.show_calibration_zone}
            aria-label="Toggle active zone outline"
            onClick={() =>
              onUpdateSettings({ show_calibration_zone: !settings.show_calibration_zone })
            }
            className={`relative h-5 w-9 rounded-full border transition-colors ${
              settings.show_calibration_zone
                ? 'border-[var(--accent-signal)]/70 bg-[var(--accent-signal)]/25'
                : 'border-[var(--rule-hairline)] bg-[var(--surface-stage)]'
            }`}
          >
            <span
              className={`block h-3.5 w-3.5 rounded-full transition-transform ${
                settings.show_calibration_zone
                  ? 'translate-x-[17px] bg-[var(--accent-signal)]'
                  : 'translate-x-[2px] bg-[var(--ink-muted)]'
              }`}
            />
          </button>
        </div>
      </div>

      {/* Collapsed-by-default Diagnostics disclosure */}
      <div className="border-t border-[var(--rule-hairline)] pt-3">
        <button
          type="button"
          onClick={() => setDiagnosticsOpen((prev) => !prev)}
          aria-expanded={diagnosticsOpen}
          className="flex w-full items-center justify-between py-1 text-[12px] font-medium text-[var(--ink-muted)] transition-colors hover:text-[var(--ink-primary)]"
        >
          <span>Diagnostics</span>
          {diagnosticsOpen ? (
            <ChevronDown size={14} strokeWidth={1.6} aria-hidden="true" />
          ) : (
            <ChevronRight size={14} strokeWidth={1.6} aria-hidden="true" />
          )}
        </button>

        {diagnosticsOpen && (
          <dl className="mt-2 grid grid-cols-2 gap-y-2 rounded-[4px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)] p-2.5 text-[11px]">
            <dt className="text-[var(--ink-muted)]">Build</dt>
            <dd className="font-mono-tabular text-right text-[var(--ink-primary)]">
              {shortCommit(commit)}
            </dd>

            <dt className="text-[var(--ink-muted)]">Frame rate</dt>
            <dd className="font-mono-tabular text-right text-[var(--ink-primary)]">
              {fps.toFixed(1)} fps
            </dd>

            <dt className="text-[var(--ink-muted)]">Inference</dt>
            <dd className="font-mono-tabular text-right text-[var(--ink-primary)]">
              {inferenceMs.toFixed(1)} ms
            </dd>

            <dt className="text-[var(--ink-muted)]">Latency</dt>
            <dd className="font-mono-tabular text-right text-[var(--ink-primary)]">
              {latencyMs.toFixed(1)} ms
            </dd>

            <dt className="text-[var(--ink-muted)]">Connection</dt>
            <dd className="font-mono-tabular text-right text-[var(--ink-primary)]">
              {CONNECTION_LABELS[connectionState]}
            </dd>
          </dl>
        )}
      </div>
    </section>
  );
}
