import { AlertTriangle, CameraOff, RefreshCw, ShieldAlert } from 'lucide-react';
import { sanitizeUserMessage } from '../lib/labels';
import type { ConnectionState, PermissionStatus } from '../types/protocol';

interface ConnectionAndPermissionStatusProps {
  connectionState: ConnectionState;
  permissions: PermissionStatus;
  errorMessage: string | null;
  errorActionPane: 'camera' | 'accessibility' | null;
  onOpenPermissionPane: (pane: 'camera' | 'accessibility') => void;
}

export function ConnectionAndPermissionStatus({
  connectionState,
  permissions,
  errorMessage,
  errorActionPane,
  onOpenPermissionPane,
}: ConnectionAndPermissionStatusProps) {
  const showReconnect = connectionState === 'reconnecting';
  const showCameraDenied = errorActionPane === 'camera' || permissions.camera === 'denied';
  const showAxDenied = errorActionPane === 'accessibility';

  if (showReconnect) {
    return (
      <div
        role="status"
        className="flex items-center gap-2.5 rounded-[4px] border border-[var(--accent-sim)]/50 bg-[var(--accent-sim)]/10 px-3 py-2 text-[12px] text-[var(--ink-primary)]"
      >
        <RefreshCw
          size={14}
          strokeWidth={1.6}
          className="animate-instrument-pulse shrink-0 text-[var(--accent-sim)]"
          aria-hidden="true"
        />
        <span>Reconnecting to the local helper. Control stays paused until connection returns.</span>
      </div>
    );
  }

  if (showCameraDenied) {
    return (
      <div
        role="alert"
        className="flex flex-wrap items-center justify-between gap-2 rounded-[4px] border border-[var(--accent-danger)]/60 bg-[var(--accent-danger)]/10 px-3 py-2 text-[12px]"
      >
        <div className="flex min-w-0 items-center gap-2 text-[var(--ink-primary)]">
          <CameraOff
            size={14}
            strokeWidth={1.6}
            className="shrink-0 text-[var(--accent-danger)]"
            aria-hidden="true"
          />
          <span>
            {sanitizeUserMessage(
              errorMessage,
              'Camera access is blocked. Allow AirPilot in System Settings to continue.',
            )}
          </span>
        </div>
        <button
          type="button"
          onClick={() => onOpenPermissionPane('camera')}
          className="shrink-0 rounded-[4px] border border-[var(--accent-danger)]/70 bg-[var(--surface-stage)] px-2.5 py-1 text-[11px] font-medium text-[var(--ink-primary)] transition-colors hover:bg-[var(--accent-danger)]/20"
        >
          Open Camera Settings
        </button>
      </div>
    );
  }

  if (showAxDenied) {
    return (
      <div
        role="alert"
        className="flex flex-wrap items-center justify-between gap-2 rounded-[4px] border border-[var(--accent-danger)]/60 bg-[var(--accent-danger)]/10 px-3 py-2 text-[12px]"
      >
        <div className="flex min-w-0 items-center gap-2 text-[var(--ink-primary)]">
          <ShieldAlert
            size={14}
            strokeWidth={1.6}
            className="shrink-0 text-[var(--accent-danger)]"
            aria-hidden="true"
          />
          <span>
            {sanitizeUserMessage(
              errorMessage,
              'Live Control stays off until Accessibility access is granted in System Settings.',
            )}
          </span>
        </div>
        <button
          type="button"
          onClick={() => onOpenPermissionPane('accessibility')}
          className="shrink-0 rounded-[4px] border border-[var(--accent-danger)]/70 bg-[var(--surface-stage)] px-2.5 py-1 text-[11px] font-medium text-[var(--ink-primary)] transition-colors hover:bg-[var(--accent-danger)]/20"
        >
          Open Accessibility Settings
        </button>
      </div>
    );
  }

  if (errorMessage) {
    return (
      <div
        role="alert"
        className="flex items-center gap-2 rounded-[4px] border border-[var(--accent-danger)]/50 bg-[var(--accent-danger)]/10 px-3 py-2 text-[12px] text-[var(--ink-primary)]"
      >
        <AlertTriangle
          size={14}
          strokeWidth={1.6}
          className="shrink-0 text-[var(--accent-danger)]"
          aria-hidden="true"
        />
        <span>
          {sanitizeUserMessage(
            errorMessage,
            'Input source is unavailable. Check your camera or switch to Replay or Synthetic.',
          )}
        </span>
      </div>
    );
  }

  return null;
}
