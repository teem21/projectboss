"""WP-14: Full-text search across project knowledge"""
from fastapi import APIRouter, Request
from core.auth import get_current_user, require_project_access
from core.database import get_db

router = APIRouter()


@router.get("/projects/{project_id}/search")
async def search(project_id: str, q: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    results: dict = {"tasks": [], "messages": [], "documents": []}

    if not q.strip():
        return results

    term = q.strip().lower()

    # Tasks
    try:
        tasks = db.table("tasks").select("id,title,description,status,priority").eq("project_id", project_id).ilike("title", f"%{term}%").limit(10).execute()
        results["tasks"] = tasks.data or []
    except Exception:
        pass

    # Messages
    try:
        msgs = db.table("messages").select("id,role,content,created_at").eq("project_id", project_id).ilike("content", f"%{term}%").limit(10).execute()
        results["messages"] = msgs.data or []
    except Exception:
        pass

    # Documents
    try:
        docs = db.table("documents").select("id,name,file_type,created_at").eq("project_id", project_id).ilike("name", f"%{term}%").limit(10).execute()
        results["documents"] = docs.data or []
    except Exception:
        pass

    return results
