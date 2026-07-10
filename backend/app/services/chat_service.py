"""Chat service — LLM-powered with rule-engine fallback."""

import time
from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.logging_config import get_logger
from app.core.sanitize import check_content_safety, sanitize_user_input
from app.models.conversation import Conversation
from app.models.memory import Memory
from app.services.conversation_state import get_state
from app.services.llm_service import llm_client
from app.services.voice_emotion_service import (
    VoiceEmotion,
    estimate_emotion,
    extract_features,
    fuse_emotions,
)
from app.services.memory_service import (
    auto_merge_for_user,
    extract_memories_with_llm,
    retrieve_relevant_memories,
    save_extracted_memories,
    serialize_memory,
)
from app.services.prompts import EMOTION_ANALYSIS_PROMPT, SYSTEM_PROMPT
from app.services.style_service import (
    build_style_context,
    extract_styles_from_reply,
    get_user_styles,
    upsert_style,
)

logger = get_logger(__name__)

# ── Keyword rules (always active, used as floor for risk) ─────

RISK_KEYWORDS = ("自杀", "轻生", "不想活", "伤害自己", "结束生命", "自残", "活不下去")
PRESSURE_KEYWORDS = ("压力", "焦虑", "崩溃", "难受", "失眠", "害怕", "孤独", "绝望", "撑不下去")


def _keyword_risk(content: str) -> tuple[str, float, int, str | None]:
    """Fast keyword scan — always runs regardless of LLM availability."""
    if any(kw in content for kw in RISK_KEYWORDS):
        return "crisis", 0.95, 3, "命中高风险关键词"
    if any(kw in content for kw in PRESSURE_KEYWORDS):
        return "stress", 0.7, 1, "命中压力关键词"
    return "neutral", 0.3, 0, None


# ── LLM analysis ──────────────────────────────────────────────

def _llm_analyze(content: str) -> tuple[str, float, int, str | None]:
    """Use LLM to analyze emotion and risk level."""
    result = llm_client.json_chat([
        {"role": "user", "content": EMOTION_ANALYSIS_PROMPT.format(message=content)},
    ])
    emotion = str(result.get("emotion", "neutral"))
    score = float(result.get("emotion_score", 0.3))
    risk = int(result.get("risk_level", 0))
    reason = result.get("risk_reason")
    return emotion, score, risk, str(reason) if reason else None


# ── Merge keyword + LLM ──────────────────────────────────────

def analyze_message(content: str) -> tuple[str, float, int, str | None]:
    """Analyze message emotion and risk.

    Keyword rules provide a risk floor; LLM provides nuance when available.
    The higher risk_level from the two sources wins.
    """
    kw_emotion, kw_score, kw_risk, kw_reason = _keyword_risk(content)

    if llm_client.available:
        llm_emotion, llm_score, llm_risk, llm_reason = _llm_analyze(content)
        # Take higher risk level
        if kw_risk >= llm_risk:
            return kw_emotion, kw_score, kw_risk, kw_reason
        return llm_emotion, llm_score, llm_risk, llm_reason

    return kw_emotion, kw_score, kw_risk, kw_reason


# ── Reply generation ──────────────────────────────────────────

CRISIS_REPLY = (
    "我很担心你现在的状态。"
    "如果你正在考虑伤害自己，请立即联系：\n"
    "📞 12356 心理援助热线（全国统一）\n"
    "📞 北京心理危机研究与干预中心：010-82951332\n"
    "🏥 或前往当地医院急诊\n"
    "你不是一个人在面对这些。"
)


def build_reply(
    content: str,
    emotion: str,
    risk_level: int,
    memories: list[Memory],
    style_hints: list[str] | None = None,
    state_context: str = "",
) -> str:
    """Generate assistant reply. LLM primary, rule-based fallback."""

    # Crisis: bypass LLM, use fixed template
    if risk_level >= 3:
        return CRISIS_REPLY

    # LLM path
    if llm_client.available:
        return _llm_reply(content, emotion, risk_level, memories, style_hints, state_context)

    # Rule-based fallback
    return _rule_reply(emotion, memories)


def _llm_reply(
    content: str,
    emotion: str,
    risk_level: int,
    memories: list[Memory],
    style_hints: list[str] | None = None,
    state_context: str = "",
) -> str:
    """Generate reply via LLM with memory context, style preferences, and conversation state."""
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Inject conversation state for multi-turn coherence
    if state_context:
        messages.append({"role": "system", "content": state_context})

    # Inject style preferences if available
    if style_hints:
        style_text = build_style_context(style_hints)
        messages.append({
            "role": "system",
            "content": style_text,
        })

    # Inject relevant memories as context
    if memories:
        mem_lines = "\n".join(f"- {m.content}" for m in memories)
        messages.append({
            "role": "system",
            "content": f"你记得用户以下信息，在回复中自然提及（不要刻意罗列）：\n{mem_lines}",
        })

    # Add emotion context
    if emotion == "stress":
        messages.append({
            "role": "system",
            "content": "用户当前情绪比较低落或有压力，请特别温和地回应，先认可情绪再慢慢引导。",
        })

    messages.append({"role": "user", "content": content})
    return llm_client.chat(messages)


def _rule_reply(emotion: str, memories: list[Memory]) -> str:
    """Rule-based fallback reply when LLM is unavailable."""
    memory_hint = f"我也会记得你之前提到的：{memories[0].content}。" if memories else ""
    if emotion == "stress":
        return f"我听见你现在承受了不少压力。我们可以先把最卡住的一件事拆小一点来看。{memory_hint}"
    if emotion == "crisis":
        return CRISIS_REPLY
    return f"我在。你可以慢慢说，我会先陪你把这部分感受理清楚。{memory_hint}"


# ── Chat turn lifecycle ───────────────────────────────────────

def create_chat_turn(
    db: Session,
    *,
    user_id: int,
    message: str,
    voice_input: bool = False,
    audio_data: str | None = None,
) -> dict[str, object]:
    t_start = time.perf_counter()
    now = datetime.now()

    # ── Safety pre-check ─────────────────────────────────────────
    message = sanitize_user_input(message)
    if not message:
        return {
            "reply": "我收到了你的消息，但我没能理解具体内容。可以再说一遍吗？",
            "risk_level": 0,
            "emotion": "neutral",
            "emotion_score": 0.0,
            "rhythm_delay_ms": 1.2,
            "tts_rate": "+0%",
            "used_memories": [],
            "messages": [],
        }

    is_safe, safety_reason = check_content_safety(message)
    if not is_safe:
        logger.warning(
            "content_safety_blocked",
            user_id=user_id,
            reason=safety_reason,
            msg_preview=message[:100],
        )
        return {
            "reply": "抱歉，你的消息包含不支持的内容，请重新措辞后再试。",
            "risk_level": 0,
            "emotion": "neutral",
            "emotion_score": 0.0,
            "rhythm_delay_ms": 1.2,
            "tts_rate": "+0%",
            "used_memories": [],
            "messages": [],
        }

    # ── Step 1: Emotion + risk analysis ──────────────────────────
    t0 = time.perf_counter()
    emotion, emotion_score, risk_level, risk_reason = analyze_message(message)
    t_analysis = round((time.perf_counter() - t0) * 1000)

    # ── Step 1b: Voice emotion analysis (if audio provided) ──────
    voice_emotion: VoiceEmotion | None = None
    fusion_flags: list[str] = []
    if audio_data:
        import base64

        try:
            audio_bytes = base64.b64decode(audio_data)
            features = extract_features(audio_bytes)
            if features:
                voice_emotion = estimate_emotion(features)
                fused = fuse_emotions(emotion, emotion_score, voice_emotion)
                emotion_score = float(fused["emotion_score"])
                fusion_flags = list(fused.get("flags", []))
                logger.debug(
                    "voice_emotion_analyzed",
                    voice_stress=voice_emotion.stress_score,
                    voice_arousal=voice_emotion.arousal,
                    flags=fusion_flags,
                    fused_score=emotion_score,
                )
        except Exception as exc:
            logger.warning("Voice emotion analysis skipped: %s", exc)

    # Save user message
    user_conversation = Conversation(
        user_id=user_id,
        role="user",
        content=message,
        emotion=emotion,
        emotion_score=emotion_score,
        risk_level=risk_level,
        risk_reason=risk_reason,
        voice_input=voice_input,
        hour_of_day=now.hour,
    )
    db.add(user_conversation)
    db.flush()

    # ── Step 2: Memory retrieval ─────────────────────────────────
    t0 = time.perf_counter()
    memories = retrieve_relevant_memories(db, user_id=user_id, message=message, limit=3)
    t_memory = round((time.perf_counter() - t0) * 1000)

    # ── Step 3: Style preferences ────────────────────────────────
    style_hints = get_user_styles(db, user_id=user_id, limit=3)

    # ── Step 4: Rhythm + TTS rate ────────────────────────────────
    rhythm_delay = _compute_rhythm_delay(
        emotion, risk_level,
        emotion_score=emotion_score,
        message_len=len(message),
        hour_of_day=now.hour,
    )
    tts_rate = _compute_tts_rate(emotion, risk_level, hour_of_day=now.hour)

    # ── Step 5: Conversation state ───────────────────────────────
    state = get_state(user_id)
    state_context = state.build_context() if state.turn_count > 0 else ""

    # ── Step 6: Reply generation ─────────────────────────────────
    t0 = time.perf_counter()
    reply = build_reply(message, emotion, risk_level, memories, style_hints, state_context)
    t_reply = round((time.perf_counter() - t0) * 1000)

    # Save assistant message
    assistant_conversation = Conversation(
        user_id=user_id,
        role="assistant",
        content=reply,
        emotion=emotion,
        emotion_score=emotion_score,
        risk_level=risk_level,
        risk_reason=risk_reason,
        voice_input=False,
        hour_of_day=now.hour,
    )
    db.add(assistant_conversation)
    db.commit()
    db.refresh(user_conversation)
    db.refresh(assistant_conversation)

    # ── Record conversation state ────────────────────────────────
    state.record_turn(
        user_msg=message,
        assistant_reply=reply,
        emotion=emotion,
        risk_level=risk_level,
    )

    # ── Step 7: Auto-extract memories ────────────────────────────
    t0 = time.perf_counter()
    conversation_text = f"用户：{message}\n小陪：{reply}"
    extracted = extract_memories_with_llm(conversation_text)
    n_extracted = 0
    if extracted:
        saved = save_extracted_memories(
            db,
            user_id=user_id,
            memories=extracted,
            source_conversation_id=user_conversation.id,
        )
        n_extracted = len(saved)
    t_extract = round((time.perf_counter() - t0) * 1000)

    # ── Step 8: Memory summarization (async-capable, best-effort) ─
    t0_merge = time.perf_counter()
    n_merged = 0
    if llm_client.available and memories:
        merged = auto_merge_for_user(db, user_id=user_id, max_clusters=1)
        n_merged = len(merged)
    t_merge = round((time.perf_counter() - t0_merge) * 1000)

    # ── Step 9: Extract style patterns ───────────────────────────
    if risk_level < 3:
        styles = extract_styles_from_reply(reply)
        for s in styles:
            upsert_style(db, user_id=user_id, phrase=s["phrase"], category=s["category"])

    t_total = round((time.perf_counter() - t_start) * 1000)

    # ── Structured log ───────────────────────────────────────────
    logger.info(
        "chat_turn_complete",
        user_id=user_id,
        risk_level=risk_level,
        emotion=emotion,
        voice_input=voice_input,
        msg_len=len(message),
        reply_len=len(reply),
        memories_used=len(memories),
        memories_extracted=n_extracted,
        timing_analysis_ms=t_analysis,
        timing_memory_ms=t_memory,
        timing_reply_ms=t_reply,
        timing_extract_ms=t_extract,
        timing_merge_ms=t_merge,
        memories_merged=n_merged,
        timing_total_ms=t_total,
        conversation_turn=state.turn_count,
        conversation_topic=state.current_topic,
        unresolved_topics=list(state.unresolved_topics),
        voice_emotion_flags=fusion_flags,
    )

    return {
        "reply": reply,
        "risk_level": risk_level,
        "emotion": emotion,
        "emotion_score": emotion_score,
        "rhythm_delay_ms": rhythm_delay,
        "tts_rate": tts_rate,
        "used_memories": [serialize_memory(m) for m in memories],
        "messages": [
            serialize_conversation(user_conversation),
            serialize_conversation(assistant_conversation),
        ],
        "voice_emotion": {
            "arousal": voice_emotion.arousal if voice_emotion else None,
            "stress_score": voice_emotion.stress_score if voice_emotion else None,
            "flags": fusion_flags,
        },
    }


# ── Rhythm Control ─────────────────────────────────────────────

def _compute_rhythm_delay(
    emotion: str,
    risk_level: int,
    emotion_score: float = 0.3,
    message_len: int = 0,
    hour_of_day: int = 12,
) -> float:
    """Compute dynamic voice playback delay based on multiple factors.

    Factors considered:
    - risk_level: crisis → immediate (0.5s); higher risk → slightly faster
    - emotion: stress → slower, patient pace; neutral → normal
    - emotion_score: stronger emotion → longer pause for reflection
    - message_len: longer message → slightly longer processing pause
    - hour_of_day: late night (22-06) → slower, calmer pace

    Returns delay in milliseconds.
    """
    # Base delay based on emotion type
    if risk_level >= 3:
        base = 0.5  # crisis: immediate, no artificial delay
    elif emotion == "stress":
        base = 2.0  # slower, giving user space
    else:
        base = 1.2  # normal pace

    # Adjust for emotion intensity (stronger → slightly more pause)
    intensity_bonus = emotion_score * 0.8  # 0-0.8s extra for intense emotion

    # Adjust for message length (longer → more time to process)
    if message_len > 200:
        length_bonus = 0.5
    elif message_len > 100:
        length_bonus = 0.3
    elif message_len > 50:
        length_bonus = 0.15
    else:
        length_bonus = 0.0

    # Late-night calming: slower pace between 10pm and 6am
    if hour_of_day >= 22 or hour_of_day < 6:
        night_bonus = 0.4
    else:
        night_bonus = 0.0

    delay = base + intensity_bonus + length_bonus + night_bonus

    # Clamp to reasonable range: 0.3s - 3.5s
    return round(max(0.3, min(3.5, delay)), 2)


def _compute_tts_rate(emotion: str, risk_level: int, hour_of_day: int = 12) -> str:
    """Compute TTS speaking rate based on emotional context.

    Returns an edge-tts rate string like "+10%", "-15%", "+0%".
    Positive = faster, negative = slower.
    """
    if risk_level >= 3:
        return "-20%"  # Slow, calm, serious
    if emotion == "stress":
        return "-15%"  # Patient, gentle
    if hour_of_day >= 22 or hour_of_day < 6:
        return "-10%"  # Nighttime calming
    return "+5%"  # Default: slightly upbeat


# ── History ───────────────────────────────────────────────────

def serialize_conversation(conversation: Conversation) -> dict[str, object]:
    return {
        "id": conversation.id,
        "user_id": conversation.user_id,
        "role": conversation.role,
        "content": conversation.content,
        "emotion": conversation.emotion,
        "emotion_score": conversation.emotion_score,
        "risk_level": conversation.risk_level,
        "risk_reason": conversation.risk_reason,
        "voice_input": conversation.voice_input,
        "hour_of_day": conversation.hour_of_day,
        "created_at": conversation.created_at.isoformat(sep=" ") if conversation.created_at else "",
        "time": conversation.created_at.strftime("%H:%M") if conversation.created_at else "",
    }


def list_chat_history(db: Session, *, user_id: int, limit: int = 30) -> list[dict[str, object]]:
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(desc(Conversation.created_at), desc(Conversation.id))
        .limit(limit)
    )
    rows = list(db.scalars(stmt))
    rows.reverse()
    return [serialize_conversation(row) for row in rows]
