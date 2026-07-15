"""Multi-turn conversation state tracking.

Tracks topic shifts, unresolved topics, and conversation rhythm across turns.
Injects structured state context into LLM prompts for more coherent multi-turn dialogs.
"""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.core.logging_config import get_logger
from app.services.llm_service import llm_client
from app.services.prompts import TOPIC_CLASSIFY_PROMPT

logger = get_logger(__name__)

# ── Data structures ──────────────────────────────────────────────

TOPIC_LABELS: dict[str, str] = {
    "chitchat": "闲聊",
    "venting": "倾诉",
    "help_seeking": "求助",
    "daily": "日常分享",
}


@dataclass
class TurnRecord:
    """A single conversation turn for state tracking."""

    role: str  # "user" or "assistant"
    content_preview: str  # First 80 chars
    topic: str  # chitchat / venting / help_seeking / daily
    emotion: str
    risk_level: int
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ConversationState:
    """Per-user conversation state."""

    user_id: int
    turns: deque[TurnRecord] = field(default_factory=lambda: deque(maxlen=10))
    unresolved_topics: deque[str] = field(default_factory=lambda: deque(maxlen=5))
    recent_strategies: deque[str] = field(default_factory=lambda: deque(maxlen=5))
    current_topic: str = "daily"
    turn_count: int = 0
    consecutive_question_count: int = 0
    last_active: datetime = field(default_factory=datetime.now)

    def record_turn(
        self,
        user_msg: str,
        assistant_reply: str,
        emotion: str,
        risk_level: int,
        topic: str | None = None,
        strategy: str | None = None,
    ) -> None:
        """Record a completed turn."""
        resolved_topic = topic if topic in TOPIC_LABELS else classify_topic(user_msg)
        self.turns.append(
            TurnRecord(
                role="user",
                content_preview=user_msg[:80],
                topic=resolved_topic,
                emotion=emotion,
                risk_level=risk_level,
            )
        )
        self.turns.append(
            TurnRecord(
                role="assistant",
                content_preview=assistant_reply[:80],
                topic=resolved_topic,
                emotion=emotion,
                risk_level=risk_level,
            )
        )

        # Detect topic switch
        prev_topic = self.current_topic
        if resolved_topic != prev_topic and prev_topic in ("venting", "help_seeking"):
            # User switched away from a deep topic — it may be unresolved
            summary = f"{TOPIC_LABELS.get(prev_topic, prev_topic)}话题"
            if summary not in self.unresolved_topics:
                self.unresolved_topics.append(summary)

        self.current_topic = resolved_topic
        if strategy:
            self.recent_strategies.append(strategy)

        if "？" in assistant_reply or "?" in assistant_reply:
            self.consecutive_question_count += 1
        else:
            self.consecutive_question_count = 0

        self.turn_count += 1
        self.last_active = datetime.now()

    def build_context(self) -> str:
        """Build a concise state context string for LLM injection.

        Returns an empty string if there's no meaningful state to share.
        """
        parts: list[str] = []

        # Current topic
        topic_cn = TOPIC_LABELS.get(self.current_topic, self.current_topic)
        parts.append(f"当前话题类型：{topic_cn}")

        # Recent conversation flow (last 5 user turns for context)
        user_turns = [t for t in self.turns if t.role == "user"]
        if len(user_turns) >= 2:
            recent = user_turns[-3:]
            flow = " → ".join(
                f"[{TOPIC_LABELS.get(t.topic, t.topic)}] {t.content_preview[:30]}..."
                for t in recent
            )
            parts.append(f"最近对话脉络：{flow}")

        # Unresolved topics
        if self.unresolved_topics:
            unresolved_str = "、".join(list(self.unresolved_topics)[-3:])
            parts.append(
                f"未深入讨论的话题（可在合适时机温柔回访）：{unresolved_str}"
            )

        # Turn rhythm
        parts.append(f"当前是本次对话的第 {self.turn_count} 轮")

        if self.recent_strategies:
            parts.append(f"最近回复策略：{' -> '.join(self.recent_strategies)}")
        if self.consecutive_question_count:
            parts.append(f"已连续 {self.consecutive_question_count} 轮包含问句")

        if not parts:
            return ""

        return (
            "【对话状态】\n"
            + "\n".join(f"  - {p}" for p in parts)
            + "\n请根据对话状态自然地调整回应节奏和关注点。"
        )


# ── In-memory state store ────────────────────────────────────────

# In production, this would be Redis or DB-backed.
# For now, a simple dict with TTL cleanup.
_state_store: dict[int, ConversationState] = {}


def get_state(user_id: int) -> ConversationState:
    """Get or create conversation state for a user.

    Auto-expires states older than 2 hours (session timeout).
    """
    state = _state_store.get(user_id)
    if state is None:
        state = ConversationState(user_id=user_id)
        _state_store[user_id] = state
    elif datetime.now() - state.last_active > timedelta(hours=2):
        # Session expired — start fresh
        state = ConversationState(user_id=user_id)
        _state_store[user_id] = state
    return state


def clear_state(user_id: int) -> None:
    """Explicitly clear conversation state (e.g., user starts new chat)."""
    _state_store.pop(user_id, None)


# ── Topic classification ─────────────────────────────────────────

# Lightweight keyword patterns for fast topic hinting
_TOPIC_KEYWORDS: dict[str, list[str]] = {
    "venting": ["好累", "崩溃", "难受", "想哭", "压力", "撑不住", "焦虑", "烦躁", "委屈"],
    "help_seeking": ["怎么办", "帮我", "建议", "你觉得", "该怎么", "不知道要不要", "帮我分析"],
    "chitchat": ["哈哈", "好玩", "有趣", "好笑", "八卦", "追剧", "游戏"],
}


def _keyword_topic_hint(message: str) -> str | None:
    """Fast keyword-based topic guess. Returns None if no clear signal."""
    scores: dict[str, int] = {}
    for topic, keywords in _TOPIC_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in message)
        if score > 0:
            scores[topic] = score
    if not scores:
        return None
    return max(scores, key=lambda k: scores[k])  # type: ignore[arg-type]


def classify_topic(message: str) -> str:
    """Classify the topic of a user message.

    Uses keyword hints for speed, falls back to LLM for ambiguous cases.
    Returns one of: chitchat, venting, help_seeking, daily.
    """
    # Fast path: strong keyword signal
    hint = _keyword_topic_hint(message)
    if hint and hint != "daily":
        return hint

    # LLM path for ambiguous messages
    if llm_client.available and len(message) > 15:
        try:
            result = llm_client.json_chat(
                [{"role": "user", "content": TOPIC_CLASSIFY_PROMPT.format(message=message)}],
                temperature=0.2,
                max_tokens=64,
            )
            topic = str(result.get("topic", "daily")).strip()
            if topic in TOPIC_LABELS:
                return topic
        except Exception as exc:
            logger.debug("Topic classification LLM call failed: %s", exc)

    return "daily"
