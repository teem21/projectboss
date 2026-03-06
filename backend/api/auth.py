"""WP-3 / WP-14: Auth endpoints"""
from fastapi import APIRouter, HTTPException, Request
from core.database import get_db
from core.auth import get_current_user
from models.schemas import LoginRequest, RegisterRequest, AuthResponse, User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse)
async def register(body: RegisterRequest):
    db = get_db()
    try:
        res = db.auth.sign_up({"email": body.email, "password": body.password, "options": {"data": {"name": body.name}}})
        if not res.user or not res.session:
            raise HTTPException(400, "Registration failed")
        return AuthResponse(
            access_token=res.session.access_token,
            user=User(id=str(res.user.id), email=res.user.email or "", name=body.name, role="owner", preferences={}),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginRequest):
    db = get_db()
    try:
        res = db.auth.sign_in_with_password({"email": body.email, "password": body.password})
        if not res.user or not res.session:
            raise HTTPException(401, "Invalid credentials")
        name = res.user.user_metadata.get("name", res.user.email or "")
        return AuthResponse(
            access_token=res.session.access_token,
            user=User(id=str(res.user.id), email=res.user.email or "", name=name, role="member", preferences={}),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(401, str(e))


@router.post("/logout")
async def logout(request: Request):
    db = get_db()
    try:
        db.auth.sign_out()
    except Exception:
        pass
    return {"ok": True}


@router.get("/me", response_model=User)
async def me(request: Request):
    return await get_current_user(request)
