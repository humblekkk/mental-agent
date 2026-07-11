from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.core.limiter import limiter
from app.core.logging_config import get_logger, setup_logging
from app.core.middleware import RequestIDMiddleware, RequestLoggingMiddleware
from app.routers.auth import router as auth_router
from app.routers.chat import router as chat_router
from app.routers.feedback import router as feedback_router
from app.routers.growth import router as growth_router
from app.routers.health import router as health_router
from app.routers.memory import router as memory_router
from app.routers.pattern import router as pattern_router
from app.routers.style import router as style_router
from app.routers.voice import router as voice_router

# ── Structured logging ───────────────────────────────────────────
setup_logging()
logger = get_logger(__name__)

app = FastAPI(title="Emotion Companion AI")

# ── Rate limiting ────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# ── Middleware (order matters: last added = outermost) ────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RequestLoggingMiddleware)

# ── Routers ──────────────────────────────────────────────────────
app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(feedback_router, prefix="/api")
app.include_router(memory_router, prefix="/api")
app.include_router(pattern_router, prefix="/api")
app.include_router(growth_router, prefix="/api")
app.include_router(voice_router, prefix="/api")
app.include_router(style_router, prefix="/api")


# ── Custom rate-limit error response (Chinese message) ────────────
@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    logger.warning(
        "rate_limit_exceeded",
        client=request.client.host if request.client else "unknown",
        path=request.url.path,
    )
    return JSONResponse(
        status_code=429,
        content={
            "code": 429,
            "message": "请求过于频繁，请稍后再试",
            "data": None,
        },
    )
