"""WP-1/WP-14/WP-16: FastAPI app entry point"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from core.middleware import rate_limit_middleware, request_logging_middleware
from api.auth import router as auth_router
from api.projects import router as projects_router
from api.tasks import router as tasks_router
from api.messages import router as messages_router
from api.agents_router import router as agents_router
from api.documents import router as documents_router
from api.search import router as search_router
from api.websocket_router import router as ws_router

app = FastAPI(
    title="Projectboss API",
    description="AI-powered project management with multi-agent orchestration",
    version="1.0.0",
)

# ── CORS ────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# ── Custom middleware ────────────────────────────────────────────────
app.middleware("http")(request_logging_middleware)
app.middleware("http")(rate_limit_middleware)

# ── Routers ─────────────────────────────────────────────────────────
PREFIX = "/api/v1"
app.include_router(auth_router,      prefix=PREFIX)
app.include_router(projects_router,  prefix=PREFIX)
app.include_router(tasks_router,     prefix=PREFIX)
app.include_router(messages_router,  prefix=PREFIX)
app.include_router(agents_router,    prefix=PREFIX)
app.include_router(documents_router, prefix=PREFIX)
app.include_router(search_router,    prefix=PREFIX)
app.include_router(ws_router)  # WebSocket at /ws/...


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
