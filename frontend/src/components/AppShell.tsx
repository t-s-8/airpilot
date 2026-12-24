import type { ReactNode } from 'react';
import {
  Camera,
  Film,
  Monitor,
  Presentation,
  Settings,
  Sliders,
  Sparkles,
} from 'lucide-react';
import {
  SOURCE_DESCRIPTIONS,
  SOURCE_LABELS,
  SYNTHETIC_SCENARIO_LABELS,
} from '../lib/labels';
import type {
  ControlMode,
  NavSection,
  SessionState,
  SourceKind,
  SyntheticScenario,
} from '../types/protocol';

interface AppShellProps {
  activeSection: NavSection;
  onSelectSection: (section: NavSection) => void;
  source: SourceKind;
  syntheticScenario: string;
  onSelectSource: (source: SourceKind) => void;
  onSelectSyntheticScenario: (scenario: SyntheticScenario) => void;
  controlMode: ControlMode;
  sessionState: SessionState;
  headerControls: ReactNode;
  banner?: ReactNode;
  stage: ReactNode;
  events: ReactNode;
  inspector: ReactNode;
}

const NAV_ITEMS: ReadonlyArray<{
  id: NavSection;
  label: string;
  icon: typeof Presentation;
}> = [
  { id: 'presenter', label: 'Presenter', icon: Presentation },
  { id: 'desktop', label: 'Desktop', icon: Monitor },
  { id: 'gestures', label: 'Gestures', icon: Sliders },
  { id: 'settings', label: 'Settings', icon: Settings },
];

const VIEW_TITLES: Record<NavSection, string> = {
  presenter: 'Presenter',
  desktop: 'Desktop',
  gestures: 'Gestures',
  settings: 'Settings',
};

const SOURCE_OPTIONS: ReadonlyArray<{ id: SourceKind; icon: typeof Camera }> = [
  { id: 'camera', icon: Camera },
  { id: 'replay', icon: Film },
  { id: 'synthetic', icon: Sparkles },
];

const SYNTHETIC_SCENARIOS: ReadonlyArray<SyntheticScenario> = [
  'presenter_cycle',
  'desktop_cycle',
  'jittery_pinch',
  'no_hand',
];

export function AppShell({
  activeSection,
  onSelectSection,
  source,
  syntheticScenario,
  onSelectSource,
  onSelectSyntheticScenario,
  controlMode,
  sessionState,
  headerControls,
  banner,
  stage,
  events,
  inspector,
}: AppShellProps) {
  const modeBadge =
    sessionState === 'paused'
      ? {
          label: 'Paused',
          className:
            'border-[var(--rule-hairline)] bg-[var(--surface-panel)] text-[var(--ink-muted)]',
          dotClass: 'bg-[var(--ink-muted)]',
        }
      : controlMode === 'live'
        ? {
            label: 'Live Control',
            className:
              'border-[var(--accent-danger)]/60 bg-[var(--accent-danger)]/15 text-[var(--accent-danger)]',
            dotClass: 'bg-[var(--accent-danger)] animate-instrument-pulse',
          }
        : {
            label: 'Simulation',
            className:
              'border-[var(--accent-sim)]/50 bg-[var(--accent-sim)]/12 text-[var(--accent-sim)]',
            dotClass: 'bg-[var(--accent-sim)]',
          };

  return (
    <div className="airpilot-shell">
      {/* Left navigation rail (collapses to top bar under 900px) */}
      <aside className="shell-rail flex flex-col justify-between border-r border-[var(--rule-hairline)] bg-[var(--surface-chassis)] max-[900px]:flex-row max-[900px]:flex-wrap max-[900px]:items-center max-[900px]:gap-2 max-[900px]:border-r-0 max-[900px]:border-b max-[900px]:px-3 max-[900px]:py-2">
        <div className="flex flex-col max-[900px]:flex-row max-[900px]:items-center max-[900px]:gap-4">
          {/* Geometric brand mark */}
          <div className="flex h-[52px] items-center gap-2.5 border-b border-[var(--rule-hairline)] px-4 max-[900px]:h-auto max-[900px]:border-b-0 max-[900px]:px-0">
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="shrink-0"
            >
              <circle cx="12" cy="12" r="8.5" stroke="#31342E" strokeWidth="1.4" />
              <path
                d="M12 3.5A8.5 8.5 0 0 1 20.5 12"
                stroke="#C6E854"
                strokeWidth="1.8"
                strokeLinecap="round"
              />
              <line x1="12" y1="6.5" x2="12" y2="9.5" stroke="#EAEBE6" strokeWidth="1.3" />
              <line x1="12" y1="14.5" x2="12" y2="17.5" stroke="#EAEBE6" strokeWidth="1.3" />
              <line x1="6.5" y1="12" x2="9.5" y2="12" stroke="#EAEBE6" strokeWidth="1.3" />
              <line x1="14.5" y1="12" x2="17.5" y2="12" stroke="#EAEBE6" strokeWidth="1.3" />
              <circle cx="12" cy="12" r="1.6" fill="#C6E854" />
            </svg>
            <span className="text-[14px] font-semibold tracking-tight text-[var(--ink-primary)]">
              AirPilot
            </span>
          </div>

          {/* Primary nav items */}
          <nav
            className="flex flex-col gap-0.5 p-2.5 max-[900px]:flex-row max-[900px]:gap-1 max-[900px]:p-0"
            aria-label="Primary"
          >
            {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
              const active = activeSection === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => onSelectSection(id)}
                  aria-current={active ? 'page' : undefined}
                  className={`flex h-8 items-center gap-2.5 rounded-[4px] px-2.5 text-left text-[12px] font-medium transition-colors ${
                    active
                      ? 'bg-[var(--surface-panel)] text-[var(--ink-primary)] ring-1 ring-inset ring-[var(--rule-hairline)]'
                      : 'text-[var(--ink-muted)] hover:bg-[var(--surface-panel)]/50 hover:text-[var(--ink-primary)]'
                  }`}
                >
                  <Icon
                    size={14}
                    strokeWidth={1.6}
                    className={active ? 'text-[var(--accent-signal)]' : ''}
                    aria-hidden="true"
                  />
                  <span>{label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Bottom explicit input source selector */}
        <div className="space-y-2 border-t border-[var(--rule-hairline)] p-3 max-[900px]:flex max-[900px]:items-center max-[900px]:gap-2 max-[900px]:space-y-0 max-[900px]:border-t-0 max-[900px]:p-0">
          <div className="flex items-center justify-between text-[11px] text-[var(--ink-muted)] max-[900px]:hidden">
            <span>Input source</span>
            <span className="text-[var(--ink-primary)]">{SOURCE_LABELS[source]}</span>
          </div>

          <div
            className="grid grid-cols-1 gap-1 max-[900px]:flex max-[900px]:gap-1"
            role="radiogroup"
            aria-label="Input source"
          >
            {SOURCE_OPTIONS.map(({ id, icon: Icon }) => {
              const active = source === id;
              return (
                <button
                  key={id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => onSelectSource(id)}
                  title={SOURCE_DESCRIPTIONS[id]}
                  className={`flex h-7 items-center gap-2 rounded-[3px] border px-2 text-[11px] font-medium transition-colors ${
                    active
                      ? id === 'camera'
                        ? 'border-[var(--accent-signal)]/50 bg-[var(--accent-signal)]/10 text-[var(--ink-primary)]'
                        : 'border-[var(--accent-sim)]/50 bg-[var(--accent-sim)]/12 text-[var(--accent-sim)]'
                      : 'border-transparent bg-transparent text-[var(--ink-muted)] hover:border-[var(--rule-hairline)] hover:text-[var(--ink-primary)]'
                  }`}
                >
                  <Icon size={12} strokeWidth={1.6} aria-hidden="true" />
                  <span>{SOURCE_LABELS[id]}</span>
                </button>
              );
            })}
          </div>

          {source === 'synthetic' && (
            <label className="block space-y-1 max-[900px]:hidden">
              <span className="text-[11px] text-[var(--ink-muted)]">Scenario</span>
              <select
                value={syntheticScenario}
                onChange={(e) => onSelectSyntheticScenario(e.target.value as SyntheticScenario)}
                className="h-7 w-full rounded-[3px] border border-[var(--rule-hairline)] bg-[var(--surface-panel)] px-2 text-[11px] text-[var(--ink-primary)]"
              >
                {SYNTHETIC_SCENARIOS.map((sc) => (
                  <option key={sc} value={sc}>
                    {SYNTHETIC_SCENARIO_LABELS[sc]}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
      </aside>

      {/* Top status bar */}
      <header className="shell-header flex items-center justify-between gap-3 border-b border-[var(--rule-hairline)] bg-[var(--surface-chassis)] px-4">
        <div className="flex min-w-0 items-center gap-3">
          <h1 className="truncate text-[14px] font-semibold tracking-tight text-[var(--ink-primary)]">
            {VIEW_TITLES[activeSection]}
          </h1>
          <span
            className={`inline-flex shrink-0 items-center gap-1.5 rounded-[3px] border px-2 py-0.5 text-[11px] font-medium ${modeBadge.className}`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${modeBadge.dotClass}`} />
            <span>{modeBadge.label}</span>
          </span>
        </div>

        <div className="shrink-0">{headerControls}</div>
      </header>

      {/* Dominant central stage */}
      <main className="shell-stage flex min-h-0 flex-col gap-2.5 bg-[var(--surface-chassis)] p-3.5">
        {banner && <div className="shrink-0">{banner}</div>}
        <div className="min-h-0 flex-1">{stage}</div>
      </main>

      {/* Lower event strip */}
      <div className="shell-events min-h-0 overflow-hidden">{events}</div>

      {/* Right contextual inspector rail */}
      <aside className="shell-inspector overflow-y-auto border-l border-[var(--rule-hairline)] bg-[var(--surface-panel)] p-4 max-[900px]:border-t max-[900px]:border-l-0">
        <div className="space-y-4">{inspector}</div>
      </aside>
    </div>
  );
}
