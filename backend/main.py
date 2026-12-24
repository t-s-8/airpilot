"""FastAPI application factory for AirPilot (loopback-only local service)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from backend.config import APP_NAME, APP_VERSION, FRONTEND_DIST_DIR, resolve_build_commit
from backend.engine import AirPilotEngine
from backend.logging_config import configure_logging, get_logger
from backend.models import ClientCommand, SettingsPatch, SourceKind
from backend.websocket_server import WebSocketHub, is_allowed_origin

logger = get_logger("server")


def create_app(
    engine: AirPilotEngine | None = None,
    static_dir: Path | None = None,
    initial_source: SourceKind | None = None,
) -> FastAPI:
    """Create the FastAPI app mounting MJPEG preview, WebSocket, REST, and built UI."""
    configure_logging()
    dist_dir = (static_dir or FRONTEND_DIST_DIR).resolve()
    commit = resolve_build_commit()
    hub = WebSocketHub()
    app_engine = engine or AirPilotEngine(commit=commit, static_dir=str(dist_dir))
    app_engine.set_event_sink(hub.broadcast_threadsafe)

    if initial_source is not None:
        app_engine.settings_service.apply_patch(SettingsPatch(source=initial_source))

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
        loop = asyncio.get_running_loop()
        hub.bind_loop(loop)
        index_exists = (dist_dir / "index.html").is_file()
        logger.info(
            f"{APP_NAME} {APP_VERSION} commit={app_engine.commit[:12]} "
            f"serving_static_dir={dist_dir} index_present={index_exists}"
        )
        yield
        app_engine.shutdown()

    app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)
    app.state.engine = app_engine
    app.state.hub = hub

    @app.get("/health")
    async def health() -> dict[str, Any]:
        snap = app_engine.snapshot()
        return {
            "status": "ok",
            "app": APP_NAME,
            "version": APP_VERSION,
            "commit": app_engine.commit,
            "source": snap.source.value,
            "camera_state": snap.camera_state.value,
            "session_state": snap.session_state.value,
            "control_mode": snap.control_mode.value,
            "static_dir": str(dist_dir),
            "static_index_exists": (dist_dir / "index.html").is_file(),
            "fps": snap.fps,
            "hand_detected": snap.hand_detected,
        }

    @app.get("/api/snapshot")
    async def get_snapshot() -> dict[str, Any]:
        return app_engine.snapshot().model_dump(mode="json")

    @app.get("/api/events")
    async def get_events() -> list[dict[str, Any]]:
        return [e.model_dump(mode="json") for e in app_engine.recent_events()]

    @app.post("/api/settings")
    async def post_settings(patch: SettingsPatch) -> dict[str, Any]:
        snap = app_engine.update_settings(patch)
        return snap.model_dump(mode="json")

    @app.post("/api/command")
    async def post_command(cmd: ClientCommand) -> dict[str, Any]:
        snap = app_engine.handle_command(cmd.command, cmd.params)
        return snap.model_dump(mode="json")

    @app.get("/preview.mjpg")
    async def preview_mjpg() -> StreamingResponse:
        boundary = b"frame"

        async def _generate() -> AsyncGenerator[bytes, None]:
            seq = -1
            while True:
                jpeg, seq = await asyncio.to_thread(app_engine.camera.get_latest_jpeg, seq, 0.35)
                if jpeg is None:
                    await asyncio.sleep(0.1)
                    if app_engine.camera.state.value != "running":
                        break
                    continue
                yield (
                    b"--"
                    + boundary
                    + b"\r\nContent-Type: image/jpeg\r\nContent-Length: "
                    + str(len(jpeg)).encode("ascii")
                    + b"\r\n\r\n"
                    + jpeg
                    + b"\r\n"
                )

        return StreamingResponse(
            _generate(),
            media_type="multipart/x-mixed-replace; boundary=frame",
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
        )

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        origin = ws.headers.get("origin")
        if not is_allowed_origin(origin):
            await ws.close(code=1008)
            return
        await hub.connect(ws)
        try:
            await hub.send_event(ws, "connection_status", {"connected": True})
            await hub.send_event(ws, "session_state", app_engine.snapshot().model_dump(mode="json"))
            while True:
                raw = await ws.receive_json()
                try:
                    cmd = ClientCommand.model_validate(raw)
                except ValidationError:
                    await hub.send_event(
                        ws,
                        "error",
                        {"message": "Ignored an invalid command message."},
                    )
                    continue
                app_engine.handle_command(cmd.command, cmd.params)
        except WebSocketDisconnect:
            hub.disconnect(ws)
        except Exception:
            hub.disconnect(ws)
            # Safety invariant: disconnect stops active live control actions.
            app_engine.pause_session()

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str) -> Any:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        if full_path:
            candidate = (dist_dir / full_path).resolve()
            if candidate.is_file() and dist_dir in candidate.parents:
                return FileResponse(candidate)
        index_file = dist_dir / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        return JSONResponse(
            status_code=503,
            content={"message": "Frontend build not found. Run npm run build in frontend/."},
        )

    return app


app = create_app()
