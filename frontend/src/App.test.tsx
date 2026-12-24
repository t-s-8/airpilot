import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { LiveStage } from './components/LiveStage';
import {
  DEFAULT_SETTINGS,
  INITIAL_SNAPSHOT,
  type EngineSnapshot,
  type VisualState,
} from './types/protocol';

class MockWebSocket {
  static OPEN = 1;
  static CONNECTING = 0;
  static CLOSING = 2;
  static CLOSED = 3;
  static instances: MockWebSocket[] = [];

  readyState = MockWebSocket.OPEN;
  sent: Array<Record<string, unknown>> = [];
  onopen: (() => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onclose: (() => void) | null = null;
  onerror: (() => void) | null = null;

  constructor(public url: string) {
    MockWebSocket.instances.push(this);
    queueMicrotask(() => {
      this.onopen?.();
    });
  }

  send(raw: string) {
    this.sent.push(JSON.parse(raw) as Record<string, unknown>);
  }

  close() {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.();
  }

  emitEvent(type: string, payload: Record<string, unknown>) {
    this.onmessage?.(
      new MessageEvent('message', {
        data: JSON.stringify({
          version: 1,
          type,
          timestamp_ms: Date.now(),
          payload,
        }),
      }),
    );
  }
}

const FORBIDDEN_UI_TERMS = [
  /mediapipe/i,
  /opencv/i,
  /fastapi/i,
  /pydantic/i,
  /quartz/i,
  /websocket/i,
  /localhost/i,
  /127\.0\.0\.1/,
  /:8765/,
  /\.py\b/i,
  /\bjson\b/i,
];

describe('AirPilot frontend', () => {
  const originalWebSocket = globalThis.WebSocket;
  const originalFetch = globalThis.fetch;

  beforeEach(() => {
    MockWebSocket.instances = [];
    vi.stubGlobal('WebSocket', MockWebSocket);
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/api/snapshot')) {
          return Promise.resolve(
            new Response(JSON.stringify(INITIAL_SNAPSHOT), {
              status: 200,
              headers: { 'Content-Type': 'application/json' },
            }),
          );
        }
        if (url.endsWith('/api/events')) {
          return Promise.resolve(
            new Response(JSON.stringify([]), {
              status: 200,
              headers: { 'Content-Type': 'application/json' },
            }),
          );
        }
        return Promise.resolve(
          new Response(JSON.stringify(INITIAL_SNAPSHOT), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }),
        );
      }),
    );
  });

  afterEach(() => {
    globalThis.WebSocket = originalWebSocket;
    globalThis.fetch = originalFetch;
    vi.unstubAllGlobals();
  });

  it('defaults to Simulation mode and contains no vendor or plumbing terms in the visible UI', async () => {
    await act(async () => {
      render(<App />);
    });

    // Simulation badge and radio active by default
    expect(screen.getByRole('radio', { name: /Simulation/i })).toHaveAttribute(
      'aria-checked',
      'true',
    );
    expect(screen.getByRole('radio', { name: /Live Control/i })).toHaveAttribute(
      'aria-checked',
      'false',
    );

    const visibleText = document.body.textContent ?? '';
    for (const pattern of FORBIDDEN_UI_TERMS) {
      expect(visibleText).not.toMatch(pattern);
    }
  });

  it('renders all 9 distinct visual states and mounts /preview.mjpg only when camera is running', () => {
    const states: VisualState[] = [
      'loading',
      'camera_blocked',
      'no_hand',
      'paused',
      'armed',
      'simulation',
      'live',
      'reconnecting',
      'error',
    ];
    const seenHeadlines = new Set<string>();
    const onOpenPermissionPane = vi.fn();

    const { rerender, container } = render(
      <LiveStage
        source="camera"
        cameraState="stopped"
        visualState="loading"
        calibration={DEFAULT_SETTINGS.calibration}
        showLandmarks
        showCalibrationZone
        landmarkFrame={null}
        cameraMessage=""
        errorMessage={null}
        errorActionPane={null}
        replayName=""
        syntheticScenario="presenter_cycle"
        pickMode={false}
        pickFirstCorner={null}
        onStageCornerClick={() => {}}
        onOpenPermissionPane={onOpenPermissionPane}
        onStartSession={() => {}}
        onSwitchToReplay={() => {}}
      />,
    );

    for (const st of states) {
      rerender(
        <LiveStage
          source="camera"
          cameraState={st === 'live' || st === 'simulation' ? 'running' : 'stopped'}
          visualState={st}
          calibration={DEFAULT_SETTINGS.calibration}
          showLandmarks
          showCalibrationZone
          landmarkFrame={null}
          cameraMessage=""
          errorMessage={st === 'camera_blocked' ? 'Camera permission is denied.' : null}
          errorActionPane={st === 'camera_blocked' ? 'camera' : null}
          replayName=""
          syntheticScenario="presenter_cycle"
          pickMode={false}
          pickFirstCorner={null}
          onStageCornerClick={() => {}}
          onOpenPermissionPane={onOpenPermissionPane}
          onStartSession={() => {}}
          onSwitchToReplay={() => {}}
        />,
      );

      const stage = container.querySelector('[data-visual-state]');
      expect(stage).toHaveAttribute('data-visual-state', st);
      seenHeadlines.add(stage?.getAttribute('aria-label') ?? '');

      if (st === 'live' || st === 'simulation') {
        expect(screen.getByAltText('Live camera preview')).toHaveAttribute('src', '/preview.mjpg');
      } else {
        expect(screen.queryByAltText('Live camera preview')).toBeNull();
      }
    }

    expect(seenHeadlines.size).toBe(9);

    // Non-camera source must never mount /preview.mjpg even when running
    rerender(
      <LiveStage
        source="replay"
        cameraState="running"
        visualState="simulation"
        calibration={DEFAULT_SETTINGS.calibration}
        showLandmarks
        showCalibrationZone
        landmarkFrame={null}
        cameraMessage=""
        errorMessage={null}
        errorActionPane={null}
        replayName="sample_clip"
        syntheticScenario="presenter_cycle"
        pickMode={false}
        pickFirstCorner={null}
        onStageCornerClick={() => {}}
        onOpenPermissionPane={onOpenPermissionPane}
        onStartSession={() => {}}
        onSwitchToReplay={() => {}}
      />,
    );
    expect(screen.queryByAltText('Live camera preview')).toBeNull();
    expect(screen.getByText(/Replay \(sample_clip\)/i)).toBeInTheDocument();

    // Blocked camera button fires open_permission_pane('camera')
    rerender(
      <LiveStage
        source="camera"
        cameraState="permission_denied"
        visualState="camera_blocked"
        calibration={DEFAULT_SETTINGS.calibration}
        showLandmarks
        showCalibrationZone
        landmarkFrame={null}
        cameraMessage=""
        errorMessage="Camera access is blocked."
        errorActionPane="camera"
        replayName=""
        syntheticScenario="presenter_cycle"
        pickMode={false}
        pickFirstCorner={null}
        onStageCornerClick={() => {}}
        onOpenPermissionPane={onOpenPermissionPane}
        onStartSession={() => {}}
        onSwitchToReplay={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Open Camera Settings' }));
    expect(onOpenPermissionPane).toHaveBeenCalledWith('camera');
  });

  it('sends update_settings when toggling an individual gesture action', async () => {
    await act(async () => {
      render(<App />);
    });
    const ws = MockWebSocket.instances[0];
    expect(ws).toBeDefined();

    fireEvent.click(screen.getByRole('button', { name: 'Gestures' }));
    const nextSlideSwitch = screen.getByRole('switch', { name: 'Toggle Next slide' });
    expect(nextSlideSwitch).toHaveAttribute('aria-checked', 'true');

    fireEvent.click(nextSlideSwitch);

    const lastCmd = ws.sent[ws.sent.length - 1];
    expect(lastCmd).toEqual({
      command: 'update_settings',
      params: {
        enabled_actions: {
          ...DEFAULT_SETTINGS.enabled_actions,
          next_slide: false,
        },
      },
    });
  });

  it('keeps Diagnostics collapsed by default inside Settings and reveals metrics when expanded', async () => {
    await act(async () => {
      render(<App />);
    });
    const ws = MockWebSocket.instances[0];

    const liveSnap: EngineSnapshot = {
      ...INITIAL_SNAPSHOT,
      commit: 'abc1234567890',
      fps: 29.4,
      inference_ms: 11.2,
      latency_ms: 16.5,
      visual_state: 'simulation',
      session_state: 'running',
      camera_state: 'running',
    };
    act(() => {
      ws.emitEvent('session_state', liveSnap as unknown as Record<string, unknown>);
    });

    fireEvent.click(screen.getByRole('button', { name: 'Settings' }));
    const diagButton = screen.getByRole('button', { name: 'Diagnostics' });
    expect(diagButton).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('abc1234')).toBeNull();

    fireEvent.click(diagButton);
    expect(diagButton).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('abc1234')).toBeInTheDocument();
    expect(screen.getByText('29.4 fps')).toBeInTheDocument();
    expect(screen.getByText('11.2 ms')).toBeInTheDocument();
    expect(screen.getByText('16.5 ms')).toBeInTheDocument();
  });

  it('triggers emergency_pause on Escape and Cmd+. shortcuts', async () => {
    await act(async () => {
      render(<App />);
    });
    const ws = MockWebSocket.instances[0];

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(ws.sent[ws.sent.length - 1]).toEqual({ command: 'emergency_pause', params: {} });

    fireEvent.keyDown(window, { key: '.', metaKey: true });
    expect(ws.sent[ws.sent.length - 1]).toEqual({ command: 'emergency_pause', params: {} });
  });

  it('sends update_settings when selecting a calibration preset', async () => {
    await act(async () => {
      render(<App />);
    });
    const ws = MockWebSocket.instances[0];

    const calSection = screen.getByRole('region', { name: 'Active zone calibration' });
    fireEvent.click(within(calSection).getByRole('button', { name: 'Wide' }));

    expect(ws.sent[ws.sent.length - 1]).toEqual({
      command: 'update_settings',
      params: {
        calibration: { x_min: 0.08, y_min: 0.1, x_max: 0.92, y_max: 0.9 },
      },
    });
  });
});
