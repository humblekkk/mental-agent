"""Structured inputs and outputs for the companion Agent."""

from enum import Enum

from pydantic import BaseModel, Field


class UserIntent(str, Enum):
    CHITCHAT = "chitchat"
    VENTING = "venting"
    HELP_SEEKING = "help_seeking"
    DAILY = "daily"


class ConversationStage(str, Enum):
    OPENING = "opening"
    LISTENING = "listening"
    EXPLORING = "exploring"
    SUPPORTING = "supporting"
    CLOSING = "closing"
    SAFETY = "safety"


class ResponseStrategy(str, Enum):
    LISTEN = "listen"
    CLARIFY = "clarify"
    EXPLORE = "explore"
    SUPPORT = "support"
    REVISIT = "revisit"
    SAFETY = "safety"


class MemoryUsageMode(str, Enum):
    NONE = "none"
    SUBTLE = "subtle"
    EXPLICIT = "explicit"


class AgentContext(BaseModel):
    """The bounded context the planner may use for one turn."""

    user_id: int
    message: str
    hour_of_day: int = Field(default=12, ge=0, le=23)
    voice_input: bool = False
    turn_count: int = Field(default=0, ge=0)
    current_topic: str = "daily"
    current_stage: str = "opening"
    unresolved_topics: list[str] = Field(default_factory=list)
    recent_strategies: list[str] = Field(default_factory=list)
    consecutive_question_count: int = Field(default=0, ge=0)
    preferred_length: str = "balanced"
    advice_tendency: str = "balanced"
    question_frequency: str = "balanced"
    memory_reference: str = "subtle"
    variation_level: str = "balanced"
    strategy_weights: dict[str, float] = Field(default_factory=dict)


class AgentDecision(BaseModel):
    """A controllable decision contract, not hidden model reasoning."""

    emotion: str = "neutral"
    emotion_intensity: float = Field(default=0.3, ge=0.0, le=1.0)
    risk_level: int = Field(default=0, ge=0, le=3)
    risk_reason: str | None = None
    intent: UserIntent = UserIntent.DAILY
    conversation_stage: ConversationStage = ConversationStage.OPENING
    response_strategy: ResponseStrategy = ResponseStrategy.LISTEN
    response_variant: int = Field(default=0, ge=0, le=2)
    selected_memory_ids: list[int] = Field(default_factory=list)
    memory_usage_mode: MemoryUsageMode = MemoryUsageMode.NONE
    voice_delay_ms: int = Field(default=1200, ge=0, le=10000)
    tts_rate: str = "+0%"
    safety_action: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)

    def public_summary(self) -> dict[str, object]:
        """Return fields safe to expose for product observability."""
        return {
            "emotion": self.emotion,
            "emotion_intensity": self.emotion_intensity,
            "risk_level": self.risk_level,
            "intent": self.intent.value,
            "conversation_stage": self.conversation_stage.value,
            "response_strategy": self.response_strategy.value,
            "response_variant": self.response_variant,
            "selected_memory_ids": self.selected_memory_ids,
            "memory_usage_mode": self.memory_usage_mode.value,
            "voice_delay_ms": self.voice_delay_ms,
            "tts_rate": self.tts_rate,
            "safety_action": self.safety_action,
            "confidence": self.confidence,
        }
