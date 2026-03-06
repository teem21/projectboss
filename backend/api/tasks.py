"""WP-14: Task CRUD endpoints"""
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request
from core.auth import get_current_user, require_project_access
from core.database import get_db
from models.schemas import CreateTaskRequest, UpdateTaskRequest, PatchTaskStatusRequest, TaskResponse

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])


@router.get("/", response_model=list[TaskResponse])
async def list_tasks(project_id: str, request: Request, status: str | None = None, priority: str | None = None):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    q = db.table("tasks").select("*").eq("project_id", project_id)
    if status:
        q = q.eq("status", status)
    if priority:
        q = q.eq("priority", priority)
    result = q.order("created_at", desc=True).execute()
    return result.data or []


@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(project_id: str, body: CreateTaskRequest, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    row = {
        "project_id": project_id,
        "title": body.title,
        "description": body.description,
        "status": body.status,
        "priority": body.priority,
        "assignee_id": body.assignee_id,
        "due_date": body.due_date,
        "dependencies": [],
        "metadata": body.metadata,
        "created_at": now,
        "updated_at": now,
    }
    result = db.table("tasks").insert(row).execute()
    if not result.data:
        raise HTTPException(500, "Failed to create task")
    return result.data[0]


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(project_id: str, task_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    result = db.table("tasks").select("*").eq("id", task_id).eq("project_id", project_id).single().execute()
    if not result.data:
        raise HTTPException(404, "Task not found")
    return result.data


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(project_id: str, task_id: str, body: UpdateTaskRequest, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    updates = body.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = db.table("tasks").update(updates).eq("id", task_id).eq("project_id", project_id).execute()
    return result.data[0]


@router.patch("/{task_id}/status", response_model=TaskResponse)
async def patch_task_status(project_id: str, task_id: str, body: PatchTaskStatusRequest, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    result = db.table("tasks").update({"status": body.status, "updated_at": datetime.now(timezone.utc).isoformat()}).eq("id", task_id).eq("project_id", project_id).execute()
    return result.data[0]


@router.delete("/{task_id}", status_code=204)
async def delete_task(project_id: str, task_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    db.table("tasks").delete().eq("id", task_id).eq("project_id", project_id).execute()
