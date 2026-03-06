"""WP-14: WebSocket endpoint for real-time agent execution updates"""
from __future__ import annotations

import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from api.agents_router import register_ws, unregister_ws
from core.database import get_db

router = APIRouter()


@router.websocket("/ws/projects/{project_id}")
async def project_websocket(websocket: WebSocket, project_id: str):
    await websocket.accept()

    # Auth via query param token
    token = websocket.query_params.get("token", "")
    user_id: str | None = None
    try:
        db = get_db()
        res = db.auth.get_user(token)
        user_id = str(res.user.id) if res and res.user else None
    except Exception:
        pass

    if not user_id:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    async def send_to_client(data: dict) -> None:
        await websocket.send_text(json.dumps(data))

    register_ws(project_id, send_to_client)

    try:
        # Keep connection alive; handle incoming messages (join_project, ping)
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        unregister_ws(project_id, send_to_client)
