"""Voice router — TTS synthesis and voice listing endpoints."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.schemas.chat import TTSRequest
from app.schemas.common import success
from app.services.voice_service import list_voices, synthesize_speech

router = APIRouter(prefix="/voice", tags=["voice"])


@router.get("/voices")
def get_voices() -> dict[str, object]:
    """List available TTS voices."""
    return success(list_voices())


@router.post("/tts")
async def tts_synthesize(payload: TTSRequest) -> Response:
    """Synthesize text to speech, returning audio/mpeg bytes."""
    try:
        audio_bytes = await synthesize_speech(
            text=payload.text,
            voice=payload.voice,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={"Content-Disposition": "inline"},
    )
