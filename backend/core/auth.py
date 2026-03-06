from fastapi import HTTPException, Request
from core.database import get_db
from models.schemas import User


async def get_current_user(request: Request) -> User:
    """Extract and validate JWT from Authorization header."""
    token = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing authentication token")

    db = get_db()
    try:
        response = db.auth.get_user(token)
        if not response or not response.user:
            raise HTTPException(status_code=401, detail="Invalid or expired token")

        u = response.user
        return User(
            id=str(u.id),
            email=u.email or "",
            name=u.user_metadata.get("name", u.email or ""),
            role="member",
            preferences={},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


async def require_project_access(project_id: str, user: User) -> bool:
    """Check if user is owner or member of the project."""
    db = get_db()
    result = db.table("projects").select("owner_id").eq("id", project_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Project not found")
    if result.data["owner_id"] == user.id:
        return True
    # Check project_members table
    member = (
        db.table("project_members")
        .select("id")
        .eq("project_id", project_id)
        .eq("user_id", user.id)
        .execute()
    )
    if not member.data:
        raise HTTPException(status_code=403, detail="Access denied")
    return True
