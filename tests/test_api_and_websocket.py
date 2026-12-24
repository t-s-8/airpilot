"""Integration tests for FastAPI routes, origin validation, and WebSocket events."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.engine import AirPilotEngine
from backend.main import create_app
from backend.models import ControlMode, SourceKind
from backend.settings_service import SettingsService
from tests.conftest import SpyAdapter


def _make_client(tmp_path: Path, accessible: bool = True) -> TestClient:
    svc = SettingsService(path=tmp_path / "settings.json")
    adapter = SpyAdapter(accessibility_granted=accessible)
    engine = AirPilotEngine(
        settings_service=svc,
        adapter=adapter,
        commit="a" * 40,
        static_dir=str(tmp_path),
    )
    (tmp_path / "index.html").write_text("<html><body>AirPilot test</body></html>", encoding="utf-8")
    app = create_app(engine=engine, static_dir=tmp_path, initial_source=SourceKind.SYNTHETIC)
    return TestClient(app)


def test_health_exposes_commit_and_static_info(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["commit"] == "a" * 40
        assert body["control_mode"] == ControlMode.SIMULATION.value
        assert body["static_index_exists"] is True


def test_live_control_refused_without_accessibility_permission(tmp_path: Path) -> None:
    with _make_client(tmp_path, accessible=False) as client:
        resp = client.post("/api/settings", json={"control_mode": "live"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["control_mode"] == "simulation"
        assert body["error_action_pane"] == "accessibility"


def test_websocket_rejects_disallowed_origin(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        try:
            with client.websocket_connect("/ws", headers={"origin": "https://evil.example"}):
                raise AssertionError("Should have rejected non-loopback origin")
        except Exception:
            pass


def test_websocket_streams_initial_state_and_rejects_unknown_command(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client, client.websocket_connect("/ws") as ws:
        conn = ws.receive_json()
        assert conn["type"] == "connection_status"
        assert conn["payload"]["connected"] is True

        snap = ws.receive_json()
        assert snap["type"] == "session_state"
        assert snap["payload"]["control_mode"] == "simulation"

        ws.send_json({"command": "run_shell", "params": {"cmd": "id"}})
        err = ws.receive_json()
        assert err["type"] == "error"
        assert "invalid" in err["payload"]["message"].lower()


def test_synthetic_session_start_and_emergency_pause(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        started = client.post("/api/command", json={"command": "start_session"}).json()
        assert started["session_state"] == "running"
        assert started["camera_state"] == "running"

        paused = client.post("/api/command", json={"command": "emergency_pause"}).json()
        assert paused["session_state"] == "paused"
        assert paused["visual_state"] == "paused"

        stopped = client.post("/api/command", json={"command": "stop_session"}).json()
        assert stopped["session_state"] == "idle"
        assert stopped["camera_state"] == "stopped"
