"""WP-14: Project CRUD endpoints"""
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request
from core.auth import get_current_user, require_project_access
from core.database import get_db
from models.schemas import CreateProjectRequest, UpdateProjectRequest, ProjectResponse

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/", response_model=list[ProjectResponse])
async def list_projects(request: Request):
    user = await get_current_user(request)
    db = get_db()
    result = db.table("projects").select("*").eq("owner_id", user.id).neq("status", "deleted").order("created_at", desc=True).execute()
    return result.data or []


@router.post("/", response_model=ProjectResponse, status_code=201)
async def create_project(body: CreateProjectRequest, request: Request):
    user = await get_current_user(request)
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    row = {
        "name": body.name,
        "description": body.description,
        "owner_id": user.id,
        "settings": body.settings,
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    result = db.table("projects").insert(row).execute()
    if not result.data:
        raise HTTPException(500, "Failed to create project")
    return result.data[0]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    result = db.table("projects").select("*").eq("id", project_id).single().execute()
    if not result.data:
        raise HTTPException(404, "Project not found")
    return result.data


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, body: UpdateProjectRequest, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    updates = body.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = db.table("projects").update(updates).eq("id", project_id).execute()
    return result.data[0]


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    db.table("projects").update({"status": "deleted"}).eq("id", project_id).execute()
