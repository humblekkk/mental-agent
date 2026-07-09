from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers.auth import router as auth_router
from app.routers.chat import router as chat_router
from app.routers.growth import router as growth_router
from app.routers.health import router as health_router
from app.routers.memory import router as memory_router
from app.routers.pattern import router as pattern_router
from app.routers.voice import router as voice_router


app = FastAPI(title="Emotion Companion AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(memory_router, prefix="/api")
app.include_router(pattern_router, prefix="/api")
app.include_router(growth_router, prefix="/api")
app.include_router(voice_router, prefix="/api")
