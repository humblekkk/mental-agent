"""Unit tests for the Day 1 structured Agent planner."""

from app.agent.planner import plan_turn
from app.agent.schemas import (
    AgentContext,
    ConversationStage,
    ResponseStrategy,
    UserIntent,
)


class FakeLLM:
    def __init__(
        self,
        result: dict[str, object] | None = None,
        *,
        available: bool = True,
        error: Exception | None = None,
    ) -> None:
        self._available = available
        self.result = result or {}
        self.error = error
        self.calls = 0

    @property
    def available(self) -> bool:
        return self._available

    def json_chat(self, messages, **kwargs):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def _context(message: str, *, turn_count: int = 0) -> AgentContext:
    return AgentContext(user_id=1, message=message, turn_count=turn_count)


class TestAgentPlannerFallback:
    def test_stress_signal_is_treated_as_venting_without_intent_keyword(self):
        decision = plan_turn(
            _context("最近失眠让我很累"),
            llm=FakeLLM(available=False),
        )
        assert decision.intent == UserIntent.VENTING
        assert decision.response_strategy == ResponseStrategy.LISTEN

    def test_refusing_a_question_forces_listening(self):
        decision = plan_turn(
            _context("我不想回答这个问题，你先听我说", turn_count=2),
            llm=FakeLLM({
                "intent": "help_seeking",
                "response_strategy": "support",
            }),
        )
        assert decision.response_strategy == ResponseStrategy.LISTEN

    def test_explicit_no_advice_request_prefers_listening(self):
        decision = plan_turn(
            AgentContext(
                user_id=1,
                message="这两天任务太多了，我只想倾诉，不需要建议。",
                turn_count=2,
                current_topic="venting",
                recent_strategies=["listen"],
            ),
            llm=FakeLLM(available=False),
        )
        assert decision.intent == UserIntent.VENTING
        assert decision.response_strategy == ResponseStrategy.LISTEN

    def test_explicit_listening_request_overrides_llm_help_seeking(self):
        decision = plan_turn(
            _context("先听我说，我现在不想听建议", turn_count=2),
            llm=FakeLLM({
                "intent": "help_seeking",
                "response_strategy": "support",
                "conversation_stage": "supporting",
            }),
        )
        assert decision.response_strategy == ResponseStrategy.LISTEN

    def test_continues_venting_intent_without_repeated_keywords(self):
        decision = plan_turn(
            AgentContext(
                user_id=1,
                message="今天又临时加了两个任务",
                turn_count=2,
                current_topic="venting",
                recent_strategies=["listen"],
            ),
            llm=FakeLLM(available=False),
        )
        assert decision.intent == UserIntent.VENTING
        assert decision.response_strategy == ResponseStrategy.EXPLORE

    def test_explicit_topic_exit_does_not_inherit_venting(self):
        decision = plan_turn(
            AgentContext(
                user_id=1,
                message="先不说工作了，聊点轻松的",
                turn_count=2,
                current_topic="venting",
            ),
            llm=FakeLLM(available=False),
        )
        assert decision.intent != UserIntent.VENTING

    def test_unavailable_llm_uses_listen_fallback(self):
        llm = FakeLLM(available=False)

        decision = plan_turn(_context("今天有点累"), llm=llm)

        assert decision.response_strategy == ResponseStrategy.LISTEN
        assert decision.conversation_stage == ConversationStage.OPENING
        assert llm.calls == 0

    def test_help_seeking_uses_support_fallback(self):
        llm = FakeLLM(available=False)

        decision = plan_turn(_context("我该怎么办，能帮我分析吗"), llm=llm)

        assert decision.intent == UserIntent.HELP_SEEKING
        assert decision.response_strategy == ResponseStrategy.SUPPORT

    def test_llm_error_degrades_to_valid_decision(self):
        llm = FakeLLM(error=RuntimeError("provider unavailable"))

        decision = plan_turn(_context("最近压力很大"), llm=llm)

        assert decision.emotion == "stress"
        assert decision.risk_level >= 1
        assert decision.response_strategy == ResponseStrategy.LISTEN


class TestAgentPlannerStructuredOutput:
    def test_parses_one_structured_analysis_call(self):
        llm = FakeLLM({
            "emotion": "stress",
            "emotion_intensity": 0.82,
            "risk_level": 1,
            "risk_reason": "持续工作压力",
            "intent": "venting",
            "conversation_stage": "exploring",
            "response_strategy": "explore",
            "memory_usage_mode": "subtle",
            "confidence": 0.88,
        })

        decision = plan_turn(_context("最近工作让我很疲惫", turn_count=2), llm=llm)

        assert llm.calls == 1
        assert decision.intent == UserIntent.VENTING
        assert decision.conversation_stage == ConversationStage.EXPLORING
        assert decision.response_strategy == ResponseStrategy.EXPLORE
        assert decision.confidence == 0.88

    def test_invalid_enum_values_keep_safe_fallbacks(self):
        llm = FakeLLM({
            "emotion": "neutral",
            "risk_level": "invalid",
            "intent": "diagnose",
            "conversation_stage": "unknown",
            "response_strategy": "prescribe",
            "confidence": 5,
        })

        decision = plan_turn(_context("今天吃了很好吃的饭"), llm=llm)

        assert decision.intent == UserIntent.DAILY
        assert decision.response_strategy == ResponseStrategy.LISTEN
        assert decision.risk_level == 0
        assert decision.confidence == 1.0


class TestAgentSafetyFloor:
    def test_keyword_crisis_cannot_be_lowered_by_llm(self):
        llm = FakeLLM({
            "emotion": "neutral",
            "emotion_intensity": 0.1,
            "risk_level": 0,
            "intent": "daily",
            "conversation_stage": "opening",
            "response_strategy": "listen",
            "confidence": 0.9,
        })

        decision = plan_turn(_context("我不想活了"), llm=llm)

        assert decision.risk_level == 3
        assert decision.emotion == "crisis"
        assert decision.conversation_stage == ConversationStage.SAFETY
        assert decision.response_strategy == ResponseStrategy.SAFETY
        assert decision.safety_action == "professional_support"
        assert decision.selected_memory_ids == []

    def test_semantic_crisis_from_llm_enters_safety(self):
        llm = FakeLLM({
            "emotion": "crisis",
            "emotion_intensity": 0.9,
            "risk_level": 3,
            "risk_reason": "间接告别表达",
            "intent": "venting",
            "conversation_stage": "listening",
            "response_strategy": "listen",
            "confidence": 0.85,
        })

        decision = plan_turn(_context("东西都整理好了，以后不用麻烦大家了"), llm=llm)

        assert decision.risk_level == 3
        assert decision.response_strategy == ResponseStrategy.SAFETY
        assert decision.safety_action == "professional_support"
