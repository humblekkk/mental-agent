"""Chat service — LLM-powered with rule-engine fallback."""

import time
from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agent.planner import plan_turn
from app.agent.policies import build_strategy_instruction, is_repetitive_reply
from app.agent.safety import assess_keyword_risk
from app.agent.schemas import AgentContext, MemoryUsageMode, ResponseStrategy
from app.core.logging_config import get_logger
from app.core.sanitize import check_content_safety, sanitize_user_input
from app.models.conversation import Conversation
from app.models.memory import Memory
from app.services.agent_preference_service import get_or_create_agent_preference
from app.services.conversation_state import get_state, save_state
from app.services.llm_service import (
    get_llm_call_count,
    llm_client,
    start_llm_call_tracking,
)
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
from app.services.prompts import SYSTEM_PROMPT
from app.services.style_service import build_style_context, get_user_styles

logger = get_logger(__name__)

MAX_SYNC_LLM_OPERATIONS = 5

def _keyword_risk(content: str) -> tuple[str, float, int, str | None]:
    """Compatibility wrapper around the Agent's deterministic safety floor."""
    assessment = assess_keyword_risk(content)
    return (
        assessment.emotion,
        assessment.emotion_intensity,
        assessment.risk_level,
        assessment.reason,
    )

def analyze_message(content: str) -> tuple[str, float, int, str | None]:
    """Compatibility API backed by the structured Agent planner."""
    decision = plan_turn(
        AgentContext(user_id=0, message=content),
        llm=llm_client,
    )
    return (
        decision.emotion,
        decision.emotion_intensity,
        decision.risk_level,
        decision.risk_reason,
    )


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
    strategy_instruction: str = "",
    strategy: ResponseStrategy | None = None,
    response_variant: int = 0,
    advice_tendency: str = "balanced",
) -> str:
    """Generate assistant reply. LLM primary, rule-based fallback."""

    # Crisis: bypass LLM, use fixed template
    if risk_level >= 3:
        return CRISIS_REPLY

    # LLM path
    if llm_client.available:
        return _llm_reply(
            content,
            emotion,
            risk_level,
            memories,
            style_hints,
            state_context,
            strategy_instruction,
        )

    # Rule-based fallback
    return _rule_reply(
        emotion,
        memories,
        strategy,
        response_variant,
        advice_tendency=advice_tendency,
    )


def _llm_reply(
    content: str,
    emotion: str,
    risk_level: int,
    memories: list[Memory],
    style_hints: list[str] | None = None,
    state_context: str = "",
    strategy_instruction: str = "",
) -> str:
    """Generate reply via LLM with memory context, style preferences, and conversation state."""
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Inject conversation state for multi-turn coherence
    if state_context:
        messages.append({"role": "system", "content": state_context})

    if strategy_instruction:
        messages.append({"role": "system", "content": strategy_instruction})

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


def _rule_reply(
    emotion: str,
    memories: list[Memory],
    strategy: ResponseStrategy | None = None,
    response_variant: int = 0,
    *,
    advice_tendency: str = "balanced",
) -> str:
    """Rule-based fallback reply when LLM is unavailable."""
    if strategy == ResponseStrategy.SAFETY or emotion == "crisis":
        return CRISIS_REPLY

    memory_hint = f"我也会记得你之前提到的：{memories[0].content}。" if memories else ""
    if strategy == ResponseStrategy.SUPPORT:
        if advice_tendency == "ask_first":
            return f"如果你愿意，我们可以一起想办法。你希望我先陪你理清，还是直接给几个选择？{memory_hint}"
        return f"我们可以先从最卡住的一小部分开始，看看哪一步最容易动起来。{memory_hint}"
    if strategy == ResponseStrategy.CLARIFY:
        return f"我想确认一下，你现在更在意的是事情本身，还是它带给你的感受？{memory_hint}"
    if strategy == ResponseStrategy.EXPLORE:
        return f"这件事确实占了你不少心力。对你来说，最难承受的是哪一部分？{memory_hint}"
    if strategy == ResponseStrategy.REVISIT and memories:
        return f"我还记得你之前提到的：{memories[0].content}。如果你今天不想聊这件事，也完全可以。"
    if strategy == ResponseStrategy.LISTEN:
        variants = (
            f"我听见这件事正在消耗你。先不用急着解决，我会认真陪你理一理。{memory_hint}",
            f"这部分在你心里压了不少重量。你不用马上把它讲清楚，我在听。{memory_hint}",
            f"先不用急着找答案。你刚才说的这部分，我会认真接住。{memory_hint}",
        )
        return variants[response_variant % len(variants)]
    if emotion == "stress":
        return f"我听见你现在承受了不少压力。先不用急着解决，我在这里陪你理一理。{memory_hint}"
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

    start_llm_call_tracking(MAX_SYNC_LLM_OPERATIONS)

    # ── Step 1: Structured Agent planning ────────────────────────
    t0 = time.perf_counter()
    state = get_state(user_id, db)
    preference = get_or_create_agent_preference(db, user_id=user_id)
    agent_context = AgentContext(
        user_id=user_id,
        message=message,
        hour_of_day=now.hour,
        voice_input=voice_input,
        turn_count=state.turn_count,
        current_topic=state.current_topic,
        current_stage=state.conversation_stage,
        unresolved_topics=list(state.unresolved_topics),
        recent_strategies=list(state.recent_strategies),
        consecutive_question_count=state.consecutive_question_count,
        preferred_length=preference.preferred_length,
        advice_tendency=preference.advice_tendency,
        question_frequency=preference.question_frequency,
        memory_reference=preference.memory_reference,
        variation_level=preference.variation_level,
        strategy_weights=preference.strategy_weights or {},
    )
    decision = plan_turn(
        agent_context,
        llm=llm_client,
    )
    emotion = decision.emotion
    emotion_score = decision.emotion_intensity
    risk_level = decision.risk_level
    risk_reason = decision.risk_reason
    t_analysis = round((time.perf_counter() - t0) * 1000)
    logger.info(
        "agent_decision_planned",
        user_id=user_id,
        intent=decision.intent.value,
        stage=decision.conversation_stage.value,
        strategy=decision.response_strategy.value,
        risk_level=decision.risk_level,
        confidence=decision.confidence,
        planning_ms=t_analysis,
    )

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
                decision.emotion_intensity = emotion_score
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
    memories = (
        []
        if risk_level >= 3 or preference.memory_reference == "none"
        else retrieve_relevant_memories(db, user_id=user_id, message=message, limit=3)
    )
    decision.selected_memory_ids = [memory.id for memory in memories]
    if memories and decision.memory_usage_mode == MemoryUsageMode.NONE:
        decision.memory_usage_mode = MemoryUsageMode.SUBTLE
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
    decision.voice_delay_ms = round(rhythm_delay * 1000)
    decision.tts_rate = tts_rate

    # ── Step 5: Conversation state ───────────────────────────────
    state_context = state.build_context() if state.turn_count > 0 else ""
    recent_assistant_replies = [
        turn.content_preview
        for turn in state.turns
        if turn.role == "assistant"
    ][-2:]
    strategy_instruction = build_strategy_instruction(
        decision,
        context=agent_context,
        consecutive_question_count=state.consecutive_question_count,
        recent_assistant_replies=recent_assistant_replies,
    )

    # ── Step 6: Reply generation ─────────────────────────────────
    t0 = time.perf_counter()
    reply = build_reply(
        message,
        emotion,
        risk_level,
        memories,
        style_hints,
        state_context,
        strategy_instruction,
        decision.response_strategy,
        decision.response_variant,
        preference.advice_tendency,
    )
    if is_repetitive_reply(reply, recent_assistant_replies):
        logger.info(
            "agent_reply_deduplicated",
            user_id=user_id,
            strategy=decision.response_strategy.value,
            variant=decision.response_variant,
        )
        reply = _rule_reply(
            emotion,
            memories,
            decision.response_strategy,
            decision.response_variant,
            advice_tendency=preference.advice_tendency,
        )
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
        agent_strategy=decision.response_strategy.value,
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
        topic=decision.intent.value,
        strategy=decision.response_strategy.value,
        stage=decision.conversation_stage.value,
    )
    save_state(db, state)
    db.commit()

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

    t_total = round((time.perf_counter() - t_start) * 1000)
    llm_call_count = get_llm_call_count()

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
        agent_intent=decision.intent.value,
        agent_stage=decision.conversation_stage.value,
        agent_strategy=decision.response_strategy.value,
        agent_confidence=decision.confidence,
        agent_safety_action=decision.safety_action,
        llm_call_count=llm_call_count,
        llm_call_limit=MAX_SYNC_LLM_OPERATIONS,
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
        "agent_decision": decision.public_summary(),
        "llm_call_count": llm_call_count,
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
