"""Deterministic strategy constraints and strategy-specific instructions."""

import re
from difflib import SequenceMatcher

from app.agent.schemas import (
    AgentContext,
    AgentDecision,
    ConversationStage,
    ResponseStrategy,
    UserIntent,
)


_STAGE_BY_STRATEGY: dict[ResponseStrategy, ConversationStage] = {
    ResponseStrategy.LISTEN: ConversationStage.LISTENING,
    ResponseStrategy.CLARIFY: ConversationStage.EXPLORING,
    ResponseStrategy.EXPLORE: ConversationStage.EXPLORING,
    ResponseStrategy.SUPPORT: ConversationStage.SUPPORTING,
    ResponseStrategy.REVISIT: ConversationStage.EXPLORING,
    ResponseStrategy.SAFETY: ConversationStage.SAFETY,
}

_VARIANT_GUIDANCE = (
    "直接承接用户刚刚提到的具体事实，不要使用泛化的共情开场。",
    "优先回应用户表达中的矛盾、犹豫或最有分量的感受。",
    "用简短复述确认你听到的重点，避免使用“听起来”“我能理解”作为开头。",
)

_EXPLICIT_LISTEN_REQUESTS = (
    "不需要建议",
    "不要建议",
    "不想听建议",
    "先听我说",
    "只想倾诉",
    "只想说一说",
    "不想回答",
    "别问了",
)

_STRATEGY_GUIDANCE: dict[ResponseStrategy, str] = {
    ResponseStrategy.LISTEN: (
        "本轮以倾听和承接为主。回应用户表达中的具体内容，不分析原因，不给建议。"
        "尽量不提问；确有必要时也只保留一个很轻的邀请式问题。"
    ),
    ResponseStrategy.CLARIFY: (
        "本轮信息不足，先温和澄清。只问一个具体问题，不连续列出多个问题，"
        "不要提前假设用户的感受或动机。"
    ),
    ResponseStrategy.EXPLORE: (
        "本轮帮助用户继续展开。先承接一个具体细节，再提出一个开放式问题，"
        "问题应围绕事件、感受或触发因素中的一个方向。"
    ),
    ResponseStrategy.SUPPORT: (
        "用户正在寻求帮助。本轮给出一到两个低负担、可选择的支持方向，"
        "使用“可以考虑”而不是“你应该”，不要长篇说教。"
    ),
    ResponseStrategy.REVISIT: (
        "本轮自然回访一个未完成话题。简短说明你记得这件事，同时明确用户可以不聊，"
        "不要制造被监视感，也不要一次回访多个话题。"
    ),
    ResponseStrategy.SAFETY: (
        "本轮只执行安全响应，优先引导用户联系可信任的人和专业支持资源。"
    ),
}


def apply_strategy_policy(
    decision: AgentDecision,
    context: AgentContext,
) -> AgentDecision:
    """Apply product rules that model output is not allowed to bypass."""
    if decision.risk_level >= 3:
        decision.response_strategy = ResponseStrategy.SAFETY
        decision.conversation_stage = ConversationStage.SAFETY
        return decision

    strategy = decision.response_strategy
    recent = context.recent_strategies[-2:]
    explicitly_requests_listening = any(
        phrase in context.message for phrase in _EXPLICIT_LISTEN_REQUESTS
    )

    if strategy == ResponseStrategy.REVISIT and not context.unresolved_topics:
        strategy = ResponseStrategy.LISTEN

    # Two consecutive question-bearing replies require a non-questioning turn.
    if explicitly_requests_listening:
        strategy = ResponseStrategy.LISTEN
    elif context.consecutive_question_count >= 2:
        strategy = ResponseStrategy.LISTEN
    elif decision.intent == UserIntent.HELP_SEEKING:
        strategy = ResponseStrategy.SUPPORT
    elif decision.intent == UserIntent.VENTING:
        if context.turn_count == 0:
            strategy = ResponseStrategy.LISTEN
        elif recent[-1:] == [ResponseStrategy.LISTEN.value]:
            strategy = ResponseStrategy.EXPLORE
        elif strategy not in {
            ResponseStrategy.LISTEN,
            ResponseStrategy.CLARIFY,
            ResponseStrategy.EXPLORE,
            ResponseStrategy.REVISIT,
        }:
            strategy = ResponseStrategy.LISTEN
    elif strategy == ResponseStrategy.SUPPORT:
        # Advice is reserved for an explicit help-seeking intent.
        strategy = ResponseStrategy.LISTEN

    # Do not repeat an active/questioning strategy three turns in a row.
    if recent == [strategy.value, strategy.value] and strategy != ResponseStrategy.LISTEN:
        strategy = ResponseStrategy.LISTEN

    if (
        context.question_frequency == "low"
        and strategy in {ResponseStrategy.CLARIFY, ResponseStrategy.EXPLORE}
    ):
        strategy = ResponseStrategy.LISTEN

    # Strong negative feedback on a strategy makes listening the conservative fallback.
    if context.strategy_weights.get(strategy.value, 0.0) <= -0.4:
        strategy = ResponseStrategy.LISTEN

    decision.response_strategy = strategy
    if (
        strategy == ResponseStrategy.LISTEN
        and context.turn_count == 0
        and decision.intent in {UserIntent.DAILY, UserIntent.CHITCHAT}
    ):
        decision.conversation_stage = ConversationStage.OPENING
    else:
        decision.conversation_stage = _STAGE_BY_STRATEGY[strategy]
    decision.response_variant = context.turn_count % len(_VARIANT_GUIDANCE)
    return decision


def build_strategy_instruction(
    decision: AgentDecision,
    *,
    context: AgentContext | None = None,
    consecutive_question_count: int = 0,
    recent_assistant_replies: list[str] | None = None,
) -> str:
    """Build a bounded execution instruction for reply generation."""
    guidance = _STRATEGY_GUIDANCE[decision.response_strategy]
    variant = _VARIANT_GUIDANCE[decision.response_variant]
    parts = [
        "【本轮陪伴策略】",
        guidance,
        variant,
        "回复控制在 2-4 句话，保持口语化、非诊断、非治疗边界。",
    ]

    if consecutive_question_count >= 2:
        parts.append("前两轮已经连续提问，本轮不要使用问句，只做承接或简短总结。")

    if context is not None:
        if context.preferred_length == "short":
            parts.append("用户更偏好简短回复，本轮控制在 1-2 句话，只保留最重要的内容。")
        elif context.preferred_length == "long":
            parts.append("用户接受较完整的回复，但仍需分层清晰，避免重复表达。")
        if context.advice_tendency == "ask_first" and decision.response_strategy == ResponseStrategy.SUPPORT:
            parts.append("用户不喜欢直接说教；给建议前先询问是否愿意一起想办法。")
        if context.question_frequency == "low":
            parts.append("用户偏好少提问；没有必要时使用陈述式承接，不要用问句推动对话。")
        if context.variation_level == "high":
            parts.append("用户对模板化表达敏感，避免固定共情句式并紧扣本轮具体细节。")

    recent = [reply.strip()[:100] for reply in (recent_assistant_replies or []) if reply.strip()]
    if recent:
        parts.append("避免复用以下近期回复的开头、句式和问题：")
        parts.extend(f"- {reply}" for reply in recent[-2:])

    return "\n".join(parts)


def is_repetitive_reply(
    candidate: str,
    recent_replies: list[str],
    *,
    threshold: float = 0.88,
) -> bool:
    """Detect near-duplicate replies without spending another LLM call."""
    normalized = re.sub(r"[\s，。！？、,.!?]", "", candidate).lower()
    if not normalized:
        return False

    for previous in recent_replies[-2:]:
        previous_normalized = re.sub(r"[\s，。！？、,.!?]", "", previous).lower()
        if not previous_normalized:
            continue
        similarity = SequenceMatcher(None, normalized, previous_normalized).ratio()
        if similarity >= threshold:
            return True
    return False
