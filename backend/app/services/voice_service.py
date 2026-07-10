"""Voice service — TTS synthesis via Microsoft Edge TTS (free, great Chinese voices)."""

import io
import time

import edge_tts

from app.core.logging_config import get_logger

logger = get_logger(__name__)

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
    rate: str = "+0%",
) -> bytes:
    """Synthesize speech from text, returning MP3 bytes in-memory.

    Args:
        text: The text to synthesize (max ~1000 chars recommended).
        voice: A voice ShortName from the Edge TTS catalog.
        rate: Speaking rate adjustment, e.g. "+10%", "-15%", "+0%".

    Returns:
        MP3 audio bytes.
    """
    if voice not in VOICE_CATALOG:
        logger.warning("Unknown voice '%s', falling back to %s", voice, DEFAULT_VOICE)
        voice = DEFAULT_VOICE

    # Build SSML-like prosody string for rate control
    ssml = (
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        f'xml:lang="zh-CN">'
        f'<prosody rate="{rate}">{text}</prosody>'
        f'</speak>'
    )

    t_start = time.perf_counter()
    communicate = edge_tts.Communicate(ssml, voice)
    buffer = io.BytesIO()

    try:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                buffer.write(chunk["data"])
    except Exception as exc:
        logger.error("tts_failed", voice=voice, rate=rate, error=str(exc))
        raise RuntimeError(f"TTS synthesis failed: {exc}") from exc

    mp3_bytes = buffer.getvalue()
    if not mp3_bytes:
        raise RuntimeError("TTS synthesis produced empty audio")

    t_elapsed = round((time.perf_counter() - t_start) * 1000)
    logger.info(
        "tts_synthesized",
        voice=voice,
        rate=rate,
        text_len=len(text),
        audio_bytes=len(mp3_bytes),
        duration_ms=t_elapsed,
    )
    return mp3_bytes


def list_voices() -> list[dict[str, str]]:
    """Return the available voice catalog as a list."""
    return [
        {"id": voice_id, "name": info["name"], "gender": info["gender"], "style": info["style"]}
        for voice_id, info in VOICE_CATALOG.items()
    ]
