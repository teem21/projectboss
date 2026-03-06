"""WP-14: Chat messages + Alex K orchestration"""
from datetime import datetime, timezone
from fastapi import APIRouter, Request
from core.auth import get_current_user, require_project_access
from core.database import get_db
from core.orchestrator import AlexKOrchestrator
from models.schemas import SendMessageRequest, MessageResponse

router = APIRouter(prefix="/projects/{project_id}/messages", tags=["messages"])
_orchestrator = AlexKOrchestrator()


@router.get("/", response_model=list[MessageResponse])
async def list_messages(project_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    result = db.table("messages").select("*").eq("project_id", project_id).order("created_at").execute()
    return result.data or []


@router.post("/", response_model=MessageResponse, status_code=201)
async def send_message(project_id: str, body: SendMessageRequest, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()

    # Store user message
    db.table("messages").insert({
        "project_id": project_id,
        "role": "user",
        "content": body.content,
        "metadata": {},
        "created_at": now,
    }).execute()

    # Process through Alex K
    result = await _orchestrator.process_message(project_id, user.id, body.content)

    # Return assistant message record
    assistant_msg = (
        db.table("messages")
        .select("*")
        .eq("project_id", project_id)
        .eq("role", "assistant")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if assistant_msg.data:
        return assistant_msg.data[0]

    # Fallback
    return {
        "id": "temp",
        "project_id": project_id,
        "role": "assistant",
        "content": result.get("response", ""),
        "metadata": {},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
