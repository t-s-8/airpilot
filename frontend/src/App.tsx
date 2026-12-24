import { useCallback, useEffect, useState } from 'react';
import { ActionFeedback } from './components/ActionFeedback';
import { AppShell } from './components/AppShell';
import { CalibrationPanel } from './components/CalibrationPanel';
import { ConnectionAndPermissionStatus } from './components/ConnectionAndPermissionStatus';
import { GestureMapping } from './components/GestureMapping';
import { GestureStatus } from './components/GestureStatus';
import { LiveStage } from './components/LiveStage';
import { ModeSelector } from './components/ModeSelector';
import { SensitivitySettings } from './components/SensitivitySettings';
import { SessionControls } from './components/SessionControls';
import { useAirPilotSocket } from './hooks/useAirPilotSocket';
import type {
  CalibrationZone,
  ControlMode,
  EnabledActions,
  NavSection,
  SettingsPatch,
  SourceKind,
  SyntheticScenario,
} from './types/protocol';

function buildZoneFromCorners(
  a: { x: number; y: number },
  b: { x: number; y: number },
): CalibrationZone {
  const rawXMin = Math.min(a.x, b.x);
  const rawXMax = Math.max(a.x, b.x);
  const rawYMin = Math.min(a.y, b.y);
  const rawYMax = Math.max(a.y, b.y);

  const x_min = Math.max(0, Math.min(0.45, Number(rawXMin.toFixed(2))));
  const y_min = Math.max(0, Math.min(0.45, Number(rawYMin.toFixed(2))));
  const x_max = Math.max(Math.max(0.55, x_min + 0.2), Math.min(1, Number(rawXMax.toFixed(2))));
  const y_max = Math.max(Math.max(0.55, y_min + 0.2), Math.min(1, Number(rawYMax.toFixed(2))));
  return { x_min, y_min, x_max, y_max };
}

export function App() {
  const {
    snapshot,
    connectionState,
    landmarkFrame,
    events,
    lastError,
    lastErrorPane,
    sendCommand,
  } = useAirPilotSocket();

  const [activeSection, setActiveSection] = useState<NavSection>('presenter');
  const [pickMode, setPickMode] = useState(false);
  const [pickFirstCorner, setPickFirstCorner] = useState<{ x: number; y: number } | null>(null);

  const updateSettings = useCallback(
    (patch: SettingsPatch) => {
      sendCommand('update_settings', patch as Record<string, unknown>);
    },
    [sendCommand],
  );

  // Sync top-level app_mode when user switches between Presenter and Desktop nav views
  const handleSelectSection = useCallback(
    (section: NavSection) => {
      setActiveSection(section);
      setPickMode(false);
      setPickFirstCorner(null);
      if (section === 'presenter' || section === 'desktop') {
        if (snapshot.settings.app_mode !== section) {
          updateSettings({ app_mode: section });
        }
      }
    },
    [snapshot.settings.app_mode, updateSettings],
  );

  // Emergency pause keyboard shortcut: Escape or Cmd/Ctrl + .
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        if (pickMode) {
          setPickMode(false);
          setPickFirstCorner(null);
          return;
        }
        sendCommand('emergency_pause');
        return;
      }
      if ((event.metaKey || event.ctrlKey) && event.key === '.') {
        event.preventDefault();
        sendCommand('emergency_pause');
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [pickMode, sendCommand]);

  const handleTogglePickMode = useCallback(() => {
    setPickMode((prev) => !prev);
    setPickFirstCorner(null);
  }, []);

  const handleStageCornerClick = useCallback(
    (point: { x: number; y: number }) => {
      if (!pickMode) return;
      if (!pickFirstCorner) {
        setPickFirstCorner(point);
        return;
      }
      const nextZone = buildZoneFromCorners(pickFirstCorner, point);
      updateSettings({ calibration: nextZone });
      setPickMode(false);
      setPickFirstCorner(null);
    },
    [pickMode, pickFirstCorner, updateSettings],
  );

  const handleToggleAction = useCallback(
    (key: keyof EnabledActions, nextValue: boolean) => {
      updateSettings({
        enabled_actions: {
          ...snapshot.settings.enabled_actions,
          [key]: nextValue,
        },
      });
    },
    [snapshot.settings.enabled_actions, updateSettings],
  );

  const handleChangeControlMode = useCallback(
    (mode: ControlMode) => {
      updateSettings({ control_mode: mode });
    },
    [updateSettings],
  );

  const handleSelectSource = useCallback(
    (source: SourceKind) => {
      sendCommand('set_source', { source });
    },
    [sendCommand],
  );

  const handleSelectSyntheticScenario = useCallback(
    (scenario: SyntheticScenario) => {
      sendCommand('set_synthetic_scenario', { scenario });
    },
    [sendCommand],
  );

  const handleOpenPermissionPane = useCallback(
    (pane: 'camera' | 'accessibility') => {
      sendCommand('open_permission_pane', { pane });
    },
    [sendCommand],
  );

  const activeGesture = landmarkFrame?.gesture ?? snapshot.gesture;
  const activeFsmState = landmarkFrame?.fsm_state ?? snapshot.fsm_state;
  const handDetected = landmarkFrame?.hand_detected ?? snapshot.hand_detected;
  const cooldownRemainingMs =
    landmarkFrame?.cooldown_remaining_ms ?? snapshot.cooldown_remaining_ms;
  const fps = landmarkFrame?.fps ?? snapshot.fps;
  const inferenceMs = landmarkFrame?.inference_ms ?? snapshot.inference_ms;
  const latencyMs = landmarkFrame?.latency_ms ?? snapshot.latency_ms;

  const effectiveError = lastError ?? snapshot.error_message;
  const effectiveErrorPane = lastErrorPane ?? snapshot.error_action_pane;

  const inspectorContent = (
    <>
      <GestureStatus
        gesture={activeGesture}
        fsmState={activeFsmState}
        handDetected={handDetected}
        fingers={landmarkFrame?.fingers ?? null}
        pinchRatio={landmarkFrame?.pinch_ratio ?? null}
        cooldownRemainingMs={cooldownRemainingMs}
        cooldownMaxMs={snapshot.settings.cooldown_ms}
      />

      {(activeSection === 'presenter' || activeSection === 'desktop') && (
        <>
          <ModeSelector
            controlMode={snapshot.control_mode}
            accessibilityGranted={snapshot.permissions.accessibility === 'granted'}
            onChangeMode={handleChangeControlMode}
            onOpenAccessibility={() => handleOpenPermissionPane('accessibility')}
          />
          <CalibrationPanel
            calibration={snapshot.settings.calibration}
            pickMode={pickMode}
            pickStep={pickFirstCorner ? 'second' : 'first'}
            onTogglePickMode={handleTogglePickMode}
            onUpdateCalibration={(zone) => updateSettings({ calibration: zone })}
          />
        </>
      )}

      {activeSection === 'gestures' && (
        <GestureMapping
          enabledActions={snapshot.settings.enabled_actions}
          activeGesture={activeGesture}
          onToggleAction={handleToggleAction}
        />
      )}

      {activeSection === 'settings' && (
        <SensitivitySettings
          settings={snapshot.settings}
          commit={snapshot.commit}
          fps={fps}
          inferenceMs={inferenceMs}
          latencyMs={latencyMs}
          connectionState={connectionState}
          onUpdateSettings={updateSettings}
        />
      )}
    </>
  );

  return (
    <AppShell
      activeSection={activeSection}
      onSelectSection={handleSelectSection}
      source={snapshot.source}
      syntheticScenario={snapshot.synthetic_scenario}
      onSelectSource={handleSelectSource}
      onSelectSyntheticScenario={handleSelectSyntheticScenario}
      controlMode={snapshot.control_mode}
      sessionState={snapshot.session_state}
      headerControls={
        <SessionControls
          sessionState={snapshot.session_state}
          cameraState={snapshot.camera_state}
          onStart={() => sendCommand('start_session')}
          onPause={() => sendCommand('pause_session')}
          onResume={() => sendCommand('resume_session')}
          onStop={() => sendCommand('stop_session')}
        />
      }
      banner={
        <ConnectionAndPermissionStatus
          connectionState={connectionState}
          permissions={snapshot.permissions}
          errorMessage={effectiveError}
          errorActionPane={effectiveErrorPane}
          onOpenPermissionPane={handleOpenPermissionPane}
        />
      }
      stage={
        <LiveStage
          source={snapshot.source}
          cameraState={snapshot.camera_state}
          visualState={snapshot.visual_state}
          calibration={snapshot.settings.calibration}
          showLandmarks={snapshot.settings.show_landmarks}
          showCalibrationZone={snapshot.settings.show_calibration_zone}
          landmarkFrame={landmarkFrame}
          cameraMessage={snapshot.camera_message}
          errorMessage={effectiveError}
          errorActionPane={effectiveErrorPane}
          replayName={snapshot.replay_name}
          syntheticScenario={snapshot.synthetic_scenario}
          pickMode={pickMode}
          pickFirstCorner={pickFirstCorner}
          onStageCornerClick={handleStageCornerClick}
          onOpenPermissionPane={handleOpenPermissionPane}
          onStartSession={() => sendCommand('start_session')}
          onSwitchToReplay={() => handleSelectSource('replay')}
        />
      }
      events={<ActionFeedback events={events} />}
      inspector={inspectorContent}
    />
  );
}

export default App;
