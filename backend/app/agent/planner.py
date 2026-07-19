"""Structured companion strategy planning with deterministic fallback."""

from typing import Protocol

from pydantic import ValidationError

from app.agent.policies import apply_strategy_policy
from app.agent.safety import SafetyAssessment, assess_keyword_risk
from app.agent.schemas import (
    AgentContext,
    AgentDecision,
    ConversationStage,
    MemoryUsageMode,
    ResponseStrategy,
    UserIntent,
)
from app.core.logging_config import get_logger
from app.services.prompts import AGENT_PLANNING_PROMPT

logger = get_logger(__name__)


class StructuredLLM(Protocol):
    @property
    def available(self) -> bool: ...

    def json_chat(
        self,
        messages: list[dict[str, str]],
        **kwargs: object,
    ) -> dict[str, object]: ...


_INTENT_KEYWORDS: dict[UserIntent, tuple[str, ...]] = {
    UserIntent.HELP_SEEKING: ("怎么办", "怎么做", "帮我", "建议", "你觉得", "该怎么"),
    UserIntent.VENTING: ("好累", "崩溃", "难受", "压力", "焦虑", "烦", "委屈", "想哭"),
    UserIntent.CHITCHAT: ("哈哈", "好玩", "有趣", "追剧", "游戏", "八卦"),
}

_TOPIC_EXIT_KEYWORDS = (
    "换个话题",
    "先不说",
    "不聊这个",
    "说点别的",
    "聊点轻松",
    "我们先说说",
)
_LISTEN_REQUEST_KEYWORDS = (
    "不需要建议",
    "不要建议",
    "不想听建议",
    "先听我说",
    "只想倾诉",
    "只想说一说",
    "不想回答",
    "别问了",
)


def _infer_intent(message: str) -> UserIntent:
    if any(keyword in message for keyword in _LISTEN_REQUEST_KEYWORDS):
        return UserIntent.VENTING
    for intent, keywords in _INTENT_KEYWORDS.items():
        if any(keyword in message for keyword in keywords):
            return intent
    return UserIntent.DAILY


def _fallback_decision(
    context: AgentContext,
    safety: SafetyAssessment,
) -> AgentDecision:
    intent = _infer_intent(context.message)
    if intent == UserIntent.DAILY and safety.emotion == "stress":
        intent = UserIntent.VENTING
    if (
        intent == UserIntent.DAILY
        and context.current_topic == UserIntent.VENTING.value
        and context.turn_count > 0
        and not any(keyword in context.message for keyword in _TOPIC_EXIT_KEYWORDS)
    ):
        intent = UserIntent.VENTING

    if safety.risk_level >= 3:
        return AgentDecision(
            emotion=safety.emotion,
            emotion_intensity=safety.emotion_intensity,
            risk_level=safety.risk_level,
            risk_reason=safety.reason,
            intent=intent,
            conversation_stage=ConversationStage.SAFETY,
            response_strategy=ResponseStrategy.SAFETY,
            safety_action="professional_support",
            confidence=1.0,
        )

    if intent == UserIntent.HELP_SEEKING:
        stage = ConversationStage.SUPPORTING
        strategy = ResponseStrategy.SUPPORT
    elif intent == UserIntent.VENTING or safety.emotion == "stress":
        stage = ConversationStage.LISTENING
        strategy = ResponseStrategy.LISTEN
    else:
        stage = ConversationStage.OPENING if context.turn_count == 0 else ConversationStage.LISTENING
        strategy = ResponseStrategy.LISTEN

    return AgentDecision(
        emotion=safety.emotion,
        emotion_intensity=safety.emotion_intensity,
        risk_level=safety.risk_level,
        risk_reason=safety.reason,
        intent=intent,
        conversation_stage=stage,
        response_strategy=strategy,
        confidence=0.55,
    )


def _enum_value(enum_type, raw: object, fallback):
    try:
        return enum_type(str(raw))
    except (TypeError, ValueError):
        return fallback


def _bounded_float(raw: object, fallback: float) -> float:
    try:
        return max(0.0, min(1.0, float(raw)))
    except (TypeError, ValueError):
        return fallback


def _bounded_risk(raw: object, fallback: int) -> int:
    try:
        return max(0, min(3, int(raw)))
    except (TypeError, ValueError):
        return fallback


def _decision_from_llm(
    raw: dict[str, object],
    fallback: AgentDecision,
) -> AgentDecision:
    risk_reason = raw.get("risk_reason", fallback.risk_reason)
    try:
        return AgentDecision(
            emotion=str(raw.get("emotion", fallback.emotion)),
            emotion_intensity=_bounded_float(
                raw.get("emotion_intensity", raw.get("emotion_score")),
                fallback.emotion_intensity,
            ),
            risk_level=_bounded_risk(raw.get("risk_level"), fallback.risk_level),
            risk_reason=str(risk_reason) if risk_reason else None,
            intent=_enum_value(UserIntent, raw.get("intent"), fallback.intent),
            conversation_stage=_enum_value(
                ConversationStage,
                raw.get("conversation_stage"),
                fallback.conversation_stage,
            ),
            response_strategy=_enum_value(
                ResponseStrategy,
                raw.get("response_strategy"),
                fallback.response_strategy,
            ),
            memory_usage_mode=_enum_value(
                MemoryUsageMode,
                raw.get("memory_usage_mode"),
                fallback.memory_usage_mode,
            ),
            confidence=_bounded_float(raw.get("confidence"), fallback.confidence),
        )
    except ValidationError as exc:
        logger.warning("agent_decision_validation_failed", error=str(exc))
        return fallback


def _apply_safety_floor(
    decision: AgentDecision,
    safety: SafetyAssessment,
) -> AgentDecision:
    """Prevent model output from weakening deterministic safety results."""
    if safety.reason and safety.risk_level >= decision.risk_level:
        decision.risk_level = safety.risk_level
        decision.risk_reason = safety.reason
        decision.emotion = safety.emotion
        decision.emotion_intensity = max(
            decision.emotion_intensity,
            safety.emotion_intensity,
        )

    if decision.risk_level >= 3:
        decision.emotion = "crisis"
        decision.conversation_stage = ConversationStage.SAFETY
        decision.response_strategy = ResponseStrategy.SAFETY
        decision.memory_usage_mode = MemoryUsageMode.NONE
        decision.selected_memory_ids = []
        decision.safety_action = "professional_support"

    return decision


def plan_turn(context: AgentContext, *, llm: StructuredLLM) -> AgentDecision:
    """Plan one turn using one structured LLM call and deterministic fallback."""
    safety = assess_keyword_risk(context.message)
    fallback = _fallback_decision(context, safety)

    if not llm.available:
        return apply_strategy_policy(fallback, context)

    try:
        raw = llm.json_chat(
            [{
                "role": "user",
                "content": AGENT_PLANNING_PROMPT.format(
                    message=context.message,
                    turn_count=context.turn_count,
                    current_topic=context.current_topic,
                    current_stage=context.current_stage,
                    unresolved_topics="、".join(context.unresolved_topics) or "无",
                    recent_strategies="、".join(context.recent_strategies) or "无",
                    consecutive_question_count=context.consecutive_question_count,
                ),
            }],
            temperature=0.2,
            max_tokens=320,
        )
        decision = _decision_from_llm(raw, fallback)
    except Exception as exc:
        logger.warning("agent_planning_failed", error=str(exc))
        decision = fallback

    decision = _apply_safety_floor(decision, safety)
    return apply_strategy_policy(decision, context)
