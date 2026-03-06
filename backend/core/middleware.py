import time
from collections import defaultdict
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse

# Simple in-memory sliding window rate limiter
_rate_windows: dict[str, list[float]] = defaultdict(list)

PUBLIC_PATHS = {"/health", "/docs", "/redoc", "/openapi.json",
                "/api/v1/auth/login", "/api/v1/auth/register"}

RATE_LIMITS = {
    "write": 30,   # per minute
    "read":  100,
    "agent": 10,
    "upload": 5,
}


def _is_write(path: str, method: str) -> bool:
    return method in ("POST", "PUT", "PATCH", "DELETE")


def _get_limit(path: str, method: str) -> int:
    if "/agents/execute" in path:
        return RATE_LIMITS["agent"]
    if "/upload" in path:
        return RATE_LIMITS["upload"]
    if _is_write(path, method):
        return RATE_LIMITS["write"]
    return RATE_LIMITS["read"]


async def rate_limit_middleware(request: Request, call_next):
    if request.url.path in PUBLIC_PATHS:
        return await call_next(request)

    user_id = request.headers.get("X-User-Id", request.client.host if request.client else "anon")
    key = f"{user_id}:{request.url.path}:{request.method}"
    limit = _get_limit(request.url.path, request.method)

    now = time.time()
    window = _rate_windows[key]
    # Keep only requests in the last 60s
    _rate_windows[key] = [t for t in window if now - t < 60]
    if len(_rate_windows[key]) >= limit:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={"Retry-After": "60"},
        )
    _rate_windows[key].append(now)
    return await call_next(request)


async def request_logging_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 1)
    print(f"{request.method} {request.url.path} → {response.status_code} ({duration}ms)")
    return response
