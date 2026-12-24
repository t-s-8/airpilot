import { useCallback, useEffect, useRef, useState } from 'react';
import {
  INITIAL_SNAPSHOT,
  type ActionEventRecord,
  type CommandName,
  type ConnectionState,
  type EngineSnapshot,
  type EventEnvelope,
  type LandmarkStreamFrame,
} from '../types/protocol';

const MAX_EVENTS = 40;
const MAX_BACKOFF_MS = 6000;

export interface AirPilotClientState {
  snapshot: EngineSnapshot;
  connectionState: ConnectionState;
  landmarkFrame: LandmarkStreamFrame | null;
  events: ActionEventRecord[];
  lastError: string | null;
  lastErrorPane: 'camera' | 'accessibility' | null;
  sendCommand: (command: CommandName, params?: Record<string, unknown>) => void;
}

function buildWsUrl(): string {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}/ws`;
}

export function useAirPilotSocket(): AirPilotClientState {
  const [snapshot, setSnapshot] = useState<EngineSnapshot>(INITIAL_SNAPSHOT);
  const [connectionState, setConnectionState] = useState<ConnectionState>('connecting');
  const [landmarkFrame, setLandmarkFrame] = useState<LandmarkStreamFrame | null>(null);
  const [events, setEvents] = useState<ActionEventRecord[]>([]);
  const [lastError, setLastError] = useState<string | null>(null);
  const [lastErrorPane, setLastErrorPane] = useState<'camera' | 'accessibility' | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);
  const attemptsRef = useRef(0);
  const unmountedRef = useRef(false);

  const sendCommand = useCallback((command: CommandName, params: Record<string, unknown> = {}) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ command, params }));
      return;
    }
    // Fallback over REST when socket is momentarily reconnecting.
    void fetch('/api/command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command, params }),
    })
      .then((res) => (res.ok ? (res.json() as Promise<EngineSnapshot>) : null))
      .then((next) => {
        if (next && !unmountedRef.current) {
          setSnapshot(next);
        }
      })
      .catch(() => {
        // Ignore transient offline error; socket reconnect loop handles recovery.
      });
  }, []);

  useEffect(() => {
    unmountedRef.current = false;

    // Fetch initial snapshot & recent events so state renders promptly.
    void fetch('/api/snapshot')
      .then((res) => (res.ok ? (res.json() as Promise<EngineSnapshot>) : null))
      .then((data) => {
        if (data && !unmountedRef.current) {
          setSnapshot(data);
        }
      })
      .catch(() => {
        // Socket loop will keep trying.
      });

    void fetch('/api/events')
      .then((res) => (res.ok ? (res.json() as Promise<ActionEventRecord[]>) : null))
      .then((data) => {
        if (Array.isArray(data) && !unmountedRef.current) {
          setEvents(data.slice(0, MAX_EVENTS));
        }
      })
      .catch(() => {
        // Non-critical initial load.
      });

    function connect() {
      if (unmountedRef.current) return;
      const url = buildWsUrl();
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = () => {
        if (unmountedRef.current) return;
        attemptsRef.current = 0;
        setConnectionState('connected');
        ws.send(JSON.stringify({ command: 'request_snapshot', params: {} }));
      };

      ws.onmessage = (event) => {
        if (unmountedRef.current) return;
        let parsed: EventEnvelope<Record<string, unknown>>;
        try {
          parsed = JSON.parse(String(event.data)) as EventEnvelope<Record<string, unknown>>;
        } catch {
          return;
        }
        const { type, payload } = parsed;
        if (type === 'connection_status') {
          setConnectionState(payload.connected ? 'connected' : 'reconnecting');
        } else if (type === 'session_state') {
          const next = payload as unknown as EngineSnapshot;
          setSnapshot(next);
          if (next.error_message) {
            setLastError(next.error_message);
            setLastErrorPane(next.error_action_pane ?? null);
          } else {
            setLastError(null);
            setLastErrorPane(null);
          }
        } else if (type === 'landmark_frame') {
          const frame = payload as unknown as LandmarkStreamFrame;
          setLandmarkFrame(frame);
        } else if (type === 'action_executed') {
          const rec = payload as unknown as ActionEventRecord;
          setEvents((prev) => [rec, ...prev].slice(0, MAX_EVENTS));
        } else if (type === 'settings_updated') {
          setSnapshot((prev) => ({
            ...prev,
            settings: {
              ...prev.settings,
              ...(payload as Partial<EngineSnapshot['settings']>),
            },
          }));
        } else if (type === 'error') {
          const message = typeof payload.message === 'string' ? payload.message : null;
          const pane =
            payload.pane === 'camera' || payload.pane === 'accessibility' ? payload.pane : null;
          setLastError(message);
          setLastErrorPane(pane);
        }
      };

      ws.onclose = () => {
        if (unmountedRef.current) return;
        wsRef.current = null;
        attemptsRef.current += 1;
        setConnectionState('reconnecting');
        const delay = Math.min(MAX_BACKOFF_MS, 500 * Math.pow(1.6, attemptsRef.current - 1));
        reconnectTimerRef.current = window.setTimeout(connect, delay);
      };

      ws.onerror = () => {
        if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
          ws.close();
        }
      };
    }

    connect();

    return () => {
      unmountedRef.current = true;
      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, []);

  // Derive visual_state override when reconnecting
  const effectiveSnapshot: EngineSnapshot =
    connectionState === 'reconnecting'
      ? { ...snapshot, visual_state: 'reconnecting' }
      : snapshot;

  return {
    snapshot: effectiveSnapshot,
    connectionState,
    landmarkFrame,
    events,
    lastError,
    lastErrorPane,
    sendCommand,
  };
}
