"""Voice service — TTS synthesis via Microsoft Edge TTS (free, great Chinese voices)."""

import io
import logging

import edge_tts

logger = logging.getLogger(__name__)

# Voice catalog: best-sounding Chinese neural voices
VOICE_CATALOG: dict[str, dict[str, str]] = {
    "zh-CN-XiaoxiaoNeural": {"name": "晓晓", "gender": "female", "style": "warm, natural"},
    "zh-CN-YunxiNeural":    {"name": "云希", "gender": "male",   "style": "calm, deep"},
    "zh-CN-XiaoyiNeural":   {"name": "晓伊", "gender": "female", "style": "gentle"},
    "zh-CN-YunyangNeural":  {"name": "云扬", "gender": "male",   "style": "bright"},
}

DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"


async def synthesize_speech(
    text: str,
    voice: str = DEFAULT_VOICE,
) -> bytes:
    """Synthesize speech from text, returning MP3 bytes in-memory.

    Args:
        text: The text to synthesize (max ~1000 chars recommended).
        voice: A voice ShortName from the Edge TTS catalog.

    Returns:
        MP3 audio bytes.
    """
    if voice not in VOICE_CATALOG:
        logger.warning("Unknown voice '%s', falling back to %s", voice, DEFAULT_VOICE)
        voice = DEFAULT_VOICE

    communicate = edge_tts.Communicate(text, voice)
    buffer = io.BytesIO()

    try:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                buffer.write(chunk["data"])
    except Exception as exc:
        logger.error("TTS synthesis failed for voice=%s: %s", voice, exc)
        raise RuntimeError(f"TTS synthesis failed: {exc}") from exc

    mp3_bytes = buffer.getvalue()
    if not mp3_bytes:
        raise RuntimeError("TTS synthesis produced empty audio")

    logger.info("TTS synthesized %d bytes with voice=%s", len(mp3_bytes), voice)
    return mp3_bytes


def list_voices() -> list[dict[str, str]]:
    """Return the available voice catalog as a list."""
    return [
        {"id": voice_id, "name": info["name"], "gender": info["gender"], "style": info["style"]}
        for voice_id, info in VOICE_CATALOG.items()
    ]
