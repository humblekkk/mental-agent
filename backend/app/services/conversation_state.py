"""Multi-turn conversation state tracking.

Tracks topic shifts, unresolved topics, and conversation rhythm across turns.
Injects structured state context into LLM prompts for more coherent multi-turn dialogs.
"""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.logging_config import get_logger
from app.models.conversation import Conversation
from app.models.conversation_session import ConversationSession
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
class TopicRecord:
    """A topic that may be revisited, resolved, or intentionally avoided."""

    summary: str
    topic: str
    status: str = "open"
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ConversationState:
    """Per-user conversation state."""

    user_id: int
    turns: deque[TurnRecord] = field(default_factory=lambda: deque(maxlen=10))
    topics: deque[TopicRecord] = field(default_factory=lambda: deque(maxlen=8))
    recent_strategies: deque[str] = field(default_factory=lambda: deque(maxlen=5))
    current_topic: str = "daily"
    conversation_stage: str = "opening"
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
        stage: str | None = None,
    ) -> None:
        """Record a completed turn."""
        resolved_topic = topic if topic in TOPIC_LABELS else classify_topic(user_msg)
        previous_user_turn = next(
            (turn for turn in reversed(self.turns) if turn.role == "user"),
            None,
        )
        self._apply_topic_outcome(user_msg)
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
            summary = (
                previous_user_turn.content_preview[:60]
                if previous_user_turn
                else f"{TOPIC_LABELS.get(prev_topic, prev_topic)}话题"
            )
            if not any(item.summary == summary for item in self.topics):
                self.topics.append(TopicRecord(summary=summary, topic=prev_topic))

        self.current_topic = resolved_topic
        if strategy:
            self.recent_strategies.append(strategy)
        if stage:
            self.conversation_stage = stage

        if "？" in assistant_reply or "?" in assistant_reply:
            self.consecutive_question_count += 1
        else:
            self.consecutive_question_count = 0

        self.turn_count += 1
        self.last_active = datetime.now()

    @property
    def unresolved_topics(self) -> deque[str]:
        return deque(
            (item.summary for item in self.topics if item.status == "open"),
            maxlen=5,
        )

    def _apply_topic_outcome(self, message: str) -> None:
        open_topics = [item for item in self.topics if item.status == "open"]
        if not open_topics:
            return
        latest = open_topics[-1]
        if any(keyword in message for keyword in ("不想聊", "别再提", "不想说", "换个话题")):
            latest.status = "avoided"
            latest.updated_at = datetime.now()
        elif any(keyword in message for keyword in ("解决了", "处理好了", "已经好了", "没事了")):
            latest.status = "resolved"
            latest.updated_at = datetime.now()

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

    def reset_session_rhythm(self) -> None:
        """Start a fresh session while retaining long-lived topic outcomes."""
        self.turns.clear()
        self.recent_strategies.clear()
        self.current_topic = "daily"
        self.conversation_stage = "opening"
        self.turn_count = 0
        self.consecutive_question_count = 0
        self.last_active = datetime.now()


# ── State persistence ────────────────────────────────────────────

# Kept only for callers without a database session, primarily isolated unit tests.
_state_store: dict[int, ConversationState] = {}


def get_state(user_id: int, db: Session | None = None) -> ConversationState:
    """Load bounded state, starting a fresh rhythm after two inactive hours."""
    if db is not None:
        row = db.scalar(
            select(ConversationSession).where(ConversationSession.user_id == user_id)
        )
        state = _state_from_row(row) if row is not None else _state_from_history(db, user_id)
        if datetime.now() - state.last_active > timedelta(hours=2):
            state.reset_session_rhythm()
        return state

    state = _state_store.get(user_id)
    if state is None:
        state = ConversationState(user_id=user_id)
        _state_store[user_id] = state
    elif datetime.now() - state.last_active > timedelta(hours=2):
        # Session expired — start fresh
        state = ConversationState(user_id=user_id)
        _state_store[user_id] = state
    return state


def save_state(db: Session, state: ConversationState) -> ConversationSession:
    """Upsert a serializable, size-bounded snapshot for one user."""
    row = db.scalar(
        select(ConversationSession).where(ConversationSession.user_id == state.user_id)
    )
    if row is None:
        row = ConversationSession(user_id=state.user_id)
        db.add(row)

    row.current_topic = state.current_topic
    row.conversation_stage = state.conversation_stage
    row.turn_count = state.turn_count
    row.consecutive_question_count = state.consecutive_question_count
    row.turns = [
        {
            "role": turn.role,
            "content_preview": turn.content_preview,
            "topic": turn.topic,
            "emotion": turn.emotion,
            "risk_level": turn.risk_level,
            "timestamp": turn.timestamp.isoformat(),
        }
        for turn in list(state.turns)[-10:]
    ]
    row.topics = [
        {
            "summary": topic.summary,
            "topic": topic.topic,
            "status": topic.status,
            "updated_at": topic.updated_at.isoformat(),
        }
        for topic in list(state.topics)[-8:]
    ]
    row.recent_strategies = list(state.recent_strategies)[-5:]
    row.last_active = state.last_active
    row.updated_at = datetime.now()
    db.flush()
    return row


def clear_state(user_id: int, db: Session | None = None) -> None:
    """Explicitly clear both cached and persisted conversation state."""
    _state_store.pop(user_id, None)
    if db is not None:
        db.execute(delete(ConversationSession).where(ConversationSession.user_id == user_id))
        db.flush()


def _state_from_row(row: ConversationSession) -> ConversationState:
    turns = deque(maxlen=10)
    for raw in row.turns or []:
        try:
            turns.append(
                TurnRecord(
                    role=str(raw["role"]),
                    content_preview=str(raw["content_preview"])[:80],
                    topic=str(raw["topic"]),
                    emotion=str(raw["emotion"]),
                    risk_level=int(raw["risk_level"]),
                    timestamp=datetime.fromisoformat(str(raw["timestamp"])),
                )
            )
        except (KeyError, TypeError, ValueError):
            logger.warning("conversation_state_turn_skipped", user_id=row.user_id)

    topics = deque(maxlen=8)
    for raw in row.topics or []:
        status = str(raw.get("status", "open"))
        if status not in {"open", "resolved", "avoided"}:
            status = "open"
        try:
            topics.append(
                TopicRecord(
                    summary=str(raw["summary"])[:80],
                    topic=str(raw.get("topic", "daily")),
                    status=status,
                    updated_at=datetime.fromisoformat(str(raw["updated_at"])),
                )
            )
        except (KeyError, TypeError, ValueError):
            logger.warning("conversation_state_topic_skipped", user_id=row.user_id)

    return ConversationState(
        user_id=row.user_id,
        turns=turns,
        topics=topics,
        recent_strategies=deque((row.recent_strategies or [])[-5:], maxlen=5),
        current_topic=row.current_topic,
        conversation_stage=row.conversation_stage,
        turn_count=row.turn_count,
        consecutive_question_count=row.consecutive_question_count,
        last_active=row.last_active,
    )


def _state_from_history(db: Session, user_id: int) -> ConversationState:
    """Bootstrap users created before state persistence from recent messages."""
    recent_desc = db.scalars(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .limit(10)
    ).all()
    conversations = list(reversed(recent_desc))
    state = ConversationState(user_id=user_id)
    pending_user: Conversation | None = None
    stage_by_strategy = {
        "listen": "listening",
        "clarify": "exploring",
        "explore": "exploring",
        "support": "supporting",
        "revisit": "exploring",
        "safety": "safety",
    }
    for conversation in conversations:
        if conversation.role == "user":
            pending_user = conversation
            continue
        if conversation.role != "assistant" or pending_user is None:
            continue
        topic = _keyword_topic_hint(pending_user.content) or "daily"
        strategy = conversation.agent_strategy or "listen"
        state.record_turn(
            pending_user.content,
            conversation.content,
            pending_user.emotion or conversation.emotion or "neutral",
            max(pending_user.risk_level or 0, conversation.risk_level or 0),
            topic=topic,
            strategy=strategy,
            stage=stage_by_strategy.get(strategy, "listening"),
        )
        pending_user = None
    return state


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
