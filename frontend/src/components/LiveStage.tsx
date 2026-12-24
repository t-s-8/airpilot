import { useEffect, useRef, type MouseEvent } from 'react';
import {
  AlertTriangle,
  CameraOff,
  Hand,
  Loader2,
  PauseCircle,
  Radio,
  RefreshCw,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { drawStageOverlay } from '../lib/handSkeleton';
import {
  SOURCE_LABELS,
  VISUAL_STATE_META,
  sanitizeUserMessage,
} from '../lib/labels';
import type {
  CalibrationZone,
  CameraState,
  LandmarkStreamFrame,
  SourceKind,
  VisualState,
} from '../types/protocol';

interface LiveStageProps {
  source: SourceKind;
  cameraState: CameraState;
  visualState: VisualState;
  calibration: CalibrationZone;
  showLandmarks: boolean;
  showCalibrationZone: boolean;
  landmarkFrame: LandmarkStreamFrame | null;
  cameraMessage: string;
  errorMessage: string | null;
  errorActionPane: 'camera' | 'accessibility' | null;
  replayName: string;
  syntheticScenario: string;
  pickMode: boolean;
  pickFirstCorner: { x: number; y: number } | null;
  onStageCornerClick: (point: { x: number; y: number }) => void;
  onOpenPermissionPane: (pane: 'camera' | 'accessibility') => void;
  onStartSession: () => void;
  onSwitchToReplay: () => void;
}

function accentForState(visualState: VisualState): string {
  switch (visualState) {
    case 'live':
      return '#E06C58';
    case 'simulation':
    case 'reconnecting':
      return '#D4B46A';
    case 'camera_blocked':
    case 'error':
      return '#E06C58';
    case 'armed':
      return '#C6E854';
    default:
      return '#989C92';
  }
}

function borderForState(visualState: VisualState): string {
  switch (visualState) {
    case 'live':
      return 'border-[var(--accent-danger)]/60';
    case 'simulation':
      return 'border-[var(--accent-sim)]/45';
    case 'armed':
      return 'border-[var(--accent-signal)]/50';
    case 'camera_blocked':
    case 'error':
      return 'border-[var(--accent-danger)]/55';
    case 'reconnecting':
      return 'border-[var(--accent-sim)]/55 border-dashed';
    default:
      return 'border-[var(--rule-hairline)]';
  }
}

export function LiveStage({
  source,
  cameraState,
  visualState,
  calibration,
  showLandmarks,
  showCalibrationZone,
  landmarkFrame,
  cameraMessage,
  errorMessage,
  errorActionPane,
  replayName,
  syntheticScenario,
  pickMode,
  pickFirstCorner,
  onStageCornerClick,
  onOpenPermissionPane,
  onStartSession,
  onSwitchToReplay,
}: LiveStageProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const showLiveImage = source === 'camera' && cameraState === 'running';
  const meta = VISUAL_STATE_META[visualState];
  const accentHex = accentForState(visualState);

  useEffect(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;

    const rect = container.getBoundingClientRect();
    const width = Math.max(320, Math.round(rect.width || 640));
    const height = Math.max(240, Math.round(rect.height || 480));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    drawStageOverlay({
      ctx,
      width,
      height,
      visualState,
      calibration,
      showCalibrationZone,
      showLandmarks,
      landmarks: landmarkFrame?.hand_detected ? landmarkFrame.landmarks : [],
      pointer: landmarkFrame?.pointer ?? null,
      pickFirstCorner,
      accentHex,
    });
  }, [
    visualState,
    calibration,
    showCalibrationZone,
    showLandmarks,
    landmarkFrame,
    pickFirstCorner,
    accentHex,
  ]);

  // Keep canvas crisp on viewport resize
  useEffect(() => {
    const container = containerRef.current;
    if (!container || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(() => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const rect = container.getBoundingClientRect();
      const width = Math.max(320, Math.round(rect.width));
      const height = Math.max(240, Math.round(rect.height));
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      drawStageOverlay({
        ctx,
        width,
        height,
        visualState,
        calibration,
        showCalibrationZone,
        showLandmarks,
        landmarks: landmarkFrame?.hand_detected ? landmarkFrame.landmarks : [],
        pointer: landmarkFrame?.pointer ?? null,
        pickFirstCorner,
        accentHex,
      });
    });
    observer.observe(container);
    return () => observer.disconnect();
  }, [
    visualState,
    calibration,
    showCalibrationZone,
    showLandmarks,
    landmarkFrame,
    pickFirstCorner,
    accentHex,
  ]);

  const handleStageClick = (e: MouseEvent<HTMLDivElement>) => {
    if (!pickMode || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    onStageCornerClick({ x, y });
  };

  const sourceDescriptor =
    source === 'camera'
      ? 'Camera'
      : source === 'replay'
        ? replayName
          ? `Replay (${replayName})`
          : 'Replay'
        : `Synthetic (${syntheticScenario.replace('_', ' ')})`;

  const showCenterCard =
    visualState === 'loading' ||
    visualState === 'camera_blocked' ||
    visualState === 'reconnecting' ||
    visualState === 'error' ||
    (!showLiveImage && visualState === 'paused' && !landmarkFrame?.hand_detected);

  return (
    <div
      ref={containerRef}
      onClick={handleStageClick}
      data-visual-state={visualState}
      data-source={source}
      className={`relative flex h-full w-full items-center justify-center overflow-hidden rounded-[6px] border bg-[var(--surface-stage)] transition-colors ${borderForState(visualState)} ${
        visualState === 'camera_blocked' || visualState === 'error'
          ? 'stage-hazard-tint'
          : visualState === 'simulation'
            ? 'stage-sim-tint'
            : !showLiveImage
              ? 'stage-reticle-grid'
              : ''
      } ${pickMode ? 'cursor-crosshair' : ''}`}
      aria-label={`Tracking stage: ${meta.label}`}
    >
      {/* Live MJPEG camera stream — strictly mounted ONLY when camera source is running */}
      {showLiveImage && (
        <img
          src="/preview.mjpg"
          alt="Live camera preview"
          className="h-full w-full object-cover"
          draggable={false}
        />
      )}

      {/* Subtle scan line during loading state */}
      {visualState === 'loading' && (
        <div
          aria-hidden="true"
          className="animate-scan-sweep pointer-events-none absolute inset-x-0 top-0 h-20 bg-gradient-to-b from-transparent via-[var(--accent-signal)]/10 to-transparent"
        />
      )}

      {/* Sharp vector canvas overlay for active zone, 21 landmarks, and pointer reticle */}
      <canvas
        ref={canvasRef}
        className="pointer-events-none absolute inset-0 h-full w-full"
        aria-hidden="true"
      />

      {/* Top-left state readout badge inside stage */}
      <div className="pointer-events-none absolute top-3 left-3 flex items-center gap-2">
        <span
          className="inline-flex items-center gap-1.5 rounded-[3px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)]/90 px-2 py-1 text-[11px] font-medium"
          style={{ color: accentHex }}
        >
          {visualState === 'loading' && (
            <Loader2 size={11} strokeWidth={1.8} className="animate-spin" aria-hidden="true" />
          )}
          {visualState === 'camera_blocked' && (
            <CameraOff size={11} strokeWidth={1.8} aria-hidden="true" />
          )}
          {visualState === 'no_hand' && <Hand size={11} strokeWidth={1.8} aria-hidden="true" />}
          {visualState === 'paused' && (
            <PauseCircle size={11} strokeWidth={1.8} aria-hidden="true" />
          )}
          {visualState === 'armed' && (
            <Radio
              size={11}
              strokeWidth={1.8}
              className="animate-instrument-pulse"
              aria-hidden="true"
            />
          )}
          {visualState === 'simulation' && (
            <ShieldCheck size={11} strokeWidth={1.8} aria-hidden="true" />
          )}
          {visualState === 'live' && (
            <Zap
              size={11}
              strokeWidth={1.8}
              className="animate-instrument-pulse"
              aria-hidden="true"
            />
          )}
          {visualState === 'reconnecting' && (
            <RefreshCw
              size={11}
              strokeWidth={1.8}
              className="animate-instrument-pulse"
              aria-hidden="true"
            />
          )}
          {visualState === 'error' && (
            <AlertTriangle size={11} strokeWidth={1.8} aria-hidden="true" />
          )}
          <span>{meta.label}</span>
        </span>

        <span className="rounded-[3px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)]/90 px-2 py-1 text-[11px] text-[var(--ink-muted)]">
          Source: {SOURCE_LABELS[source]}
        </span>
      </div>

      {/* Top-right live mode banner pill inside stage when active */}
      {(visualState === 'live' || visualState === 'simulation') && (
        <div className="pointer-events-none absolute top-3 right-3">
          <span
            className={`inline-flex items-center gap-1.5 rounded-[3px] px-2 py-1 text-[11px] font-medium ${
              visualState === 'live'
                ? 'border border-[var(--accent-danger)]/60 bg-[var(--accent-danger)]/20 text-[var(--accent-danger)]'
                : 'border border-[var(--accent-sim)]/50 bg-[var(--accent-sim)]/15 text-[var(--accent-sim)]'
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                visualState === 'live'
                  ? 'animate-instrument-pulse bg-[var(--accent-danger)]'
                  : 'bg-[var(--accent-sim)]'
              }`}
            />
            <span>{visualState === 'live' ? 'Actions active' : 'Dry run only'}</span>
          </span>
        </div>
      )}

      {/* Explicit non-camera source watermark at bottom left */}
      {source !== 'camera' && (
        <div className="pointer-events-none absolute bottom-3 left-3 rounded-[3px] border border-[var(--accent-sim)]/40 bg-[var(--surface-stage)]/90 px-2 py-1 text-[11px] text-[var(--accent-sim)]">
          {sourceDescriptor}
        </div>
      )}

      {/* Subtle corner cue for waiting-for-hand and armed states */}
      {visualState === 'no_hand' && (
        <div className="pointer-events-none absolute bottom-3 right-3 max-w-[260px] rounded-[3px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)]/92 px-2.5 py-1.5 text-right text-[11px] text-[var(--ink-muted)]">
          {meta.detail}
        </div>
      )}

      {visualState === 'armed' && (
        <div className="pointer-events-none absolute bottom-3 right-3 rounded-[3px] border border-[var(--accent-signal)]/40 bg-[var(--surface-stage)]/92 px-2.5 py-1.5 text-[11px] text-[var(--accent-signal)]">
          Hand locked — press Start to engage
        </div>
      )}

      {visualState === 'paused' && showLiveImage && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-[#111210]/55">
          <div className="flex items-center gap-2 rounded-[4px] border border-[var(--rule-hairline)] bg-[var(--surface-panel)] px-4 py-2 text-[12px] text-[var(--ink-primary)]">
            <PauseCircle size={15} strokeWidth={1.6} className="text-[var(--ink-muted)]" />
            <span>Paused — press Resume to continue</span>
          </div>
        </div>
      )}

      {/* Distinct focal state panel for blocked/loading/reconnecting/error/idle-paused */}
      {showCenterCard && (
        <div className="relative z-10 mx-4 max-w-sm rounded-[6px] border border-[var(--rule-hairline)] bg-[var(--surface-panel)]/95 p-5 text-left">
          <div className="flex items-center gap-2">
            {visualState === 'loading' && (
              <Loader2
                size={16}
                strokeWidth={1.6}
                className="animate-spin text-[var(--ink-muted)]"
                aria-hidden="true"
              />
            )}
            {visualState === 'camera_blocked' && (
              <CameraOff
                size={16}
                strokeWidth={1.6}
                className="text-[var(--accent-danger)]"
                aria-hidden="true"
              />
            )}
            {visualState === 'paused' && (
              <PauseCircle
                size={16}
                strokeWidth={1.6}
                className="text-[var(--ink-muted)]"
                aria-hidden="true"
              />
            )}
            {visualState === 'reconnecting' && (
              <RefreshCw
                size={16}
                strokeWidth={1.6}
                className="animate-instrument-pulse text-[var(--accent-sim)]"
                aria-hidden="true"
              />
            )}
            {visualState === 'error' && (
              <AlertTriangle
                size={16}
                strokeWidth={1.6}
                className="text-[var(--accent-danger)]"
                aria-hidden="true"
              />
            )}
            <h2 className="text-[14px] font-semibold text-[var(--ink-primary)]">{meta.headline}</h2>
          </div>

          <p className="mt-2 text-[12px] leading-relaxed text-[var(--ink-muted)]">
            {visualState === 'camera_blocked' || visualState === 'error'
              ? sanitizeUserMessage(errorMessage ?? cameraMessage, meta.detail)
              : meta.detail}
          </p>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            {visualState === 'camera_blocked' && (
              <>
                <button
                  type="button"
                  onClick={() => onOpenPermissionPane(errorActionPane ?? 'camera')}
                  className="inline-flex h-8 items-center rounded-[4px] border border-[var(--accent-danger)]/70 bg-[var(--accent-danger)]/15 px-3 text-[12px] font-medium text-[var(--ink-primary)] transition-colors hover:bg-[var(--accent-danger)]/25"
                >
                  {errorActionPane === 'accessibility'
                    ? 'Open Accessibility Settings'
                    : 'Open Camera Settings'}
                </button>
                <button
                  type="button"
                  onClick={onSwitchToReplay}
                  className="inline-flex h-8 items-center rounded-[4px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)] px-3 text-[12px] text-[var(--ink-muted)] transition-colors hover:text-[var(--ink-primary)]"
                >
                  Use Replay
                </button>
              </>
            )}

            {visualState === 'error' && (
              <>
                <button
                  type="button"
                  onClick={onStartSession}
                  className="inline-flex h-8 items-center rounded-[4px] bg-[var(--accent-signal)] px-3 text-[12px] font-semibold text-[#111210] transition-opacity hover:opacity-90"
                >
                  Retry
                </button>
                <button
                  type="button"
                  onClick={onSwitchToReplay}
                  className="inline-flex h-8 items-center rounded-[4px] border border-[var(--rule-hairline)] bg-[var(--surface-stage)] px-3 text-[12px] text-[var(--ink-muted)] transition-colors hover:text-[var(--ink-primary)]"
                >
                  Use Replay
                </button>
              </>
            )}

            {visualState === 'paused' && (
              <button
                type="button"
                onClick={onStartSession}
                className="inline-flex h-8 items-center rounded-[4px] bg-[var(--accent-signal)] px-3 text-[12px] font-semibold text-[#111210] transition-opacity hover:opacity-90"
              >
                Start session
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
