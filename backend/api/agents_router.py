"""WP-14: Agent execution endpoints"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, BackgroundTasks, Request
from core.auth import get_current_user, require_project_access
from core.database import get_db
from agents.openclaw_integration import ProjectbossOrchestrator
from models.schemas import AgentExecutionRequest, AgentExecutionResponse

router = APIRouter(prefix="/projects/{project_id}/agents", tags=["agents"])
_orchestrator = ProjectbossOrchestrator()

# Connected websockets per project: project_id → list of send callables
_ws_connections: dict[str, list[Any]] = {}


def register_ws(project_id: str, send_fn: Any) -> None:
    _ws_connections.setdefault(project_id, []).append(send_fn)


def unregister_ws(project_id: str, send_fn: Any) -> None:
    if project_id in _ws_connections:
        _ws_connections[project_id] = [f for f in _ws_connections[project_id] if f != send_fn]


async def broadcast(project_id: str, data: dict[str, Any]) -> None:
    for send in list(_ws_connections.get(project_id, [])):
        try:
            await send(data)
        except Exception:
            pass


async def _run_execution(project_id: str, execution_id: str, body: AgentExecutionRequest) -> None:
    db = get_db()
    try:
        db.table("agent_executions").update({"status": "running", "started_at": datetime.now(timezone.utc).isoformat()}).eq("id", execution_id).execute()
        result = await _orchestrator.run(
            project_id=project_id,
            execution_id=execution_id,
            agent_names=body.agents,
            mode=body.execution_mode,
            task_description=body.task_description,
            additional_context=body.additional_context,
            ws_broadcast=lambda data: broadcast(project_id, data),
        )
        db.table("agent_executions").update({
            "status": "completed",
            "task_output": result,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", execution_id).execute()
        await broadcast(project_id, {"type": "execution_complete", "execution_id": execution_id, "result": result})
    except Exception as e:
        db.table("agent_executions").update({"status": "failed", "error_message": str(e)}).eq("id", execution_id).execute()
        await broadcast(project_id, {"type": "execution_complete", "execution_id": execution_id, "error": str(e)})


@router.post("/execute", status_code=202)
async def execute_agents(project_id: str, body: AgentExecutionRequest, request: Request, background_tasks: BackgroundTasks):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    execution_id = str(uuid.uuid4())
    db.table("agent_executions").insert({
        "id": execution_id,
        "project_id": project_id,
        "agent_name": ",".join(body.agents),
        "execution_mode": body.execution_mode,
        "task_input": body.model_dump(),
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()
    background_tasks.add_task(_run_execution, project_id, execution_id, body)
    return {"execution_id": execution_id}


@router.get("/executions", response_model=list[AgentExecutionResponse])
async def list_executions(project_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    result = db.table("agent_executions").select("*").eq("project_id", project_id).order("created_at", desc=True).execute()
    return result.data or []


@router.get("/executions/{execution_id}")
async def get_execution(project_id: str, execution_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    result = db.table("agent_executions").select("*").eq("id", execution_id).single().execute()
    return result.data
