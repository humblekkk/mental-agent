"""Unit tests for Day 2 companion strategy policies."""

from app.agent.policies import (
    apply_strategy_policy,
    build_strategy_instruction,
    is_repetitive_reply,
)
from app.agent.schemas import (
    AgentContext,
    AgentDecision,
    ConversationStage,
    ResponseStrategy,
    UserIntent,
)


def _decision(
    *,
    intent: UserIntent = UserIntent.DAILY,
    strategy: ResponseStrategy = ResponseStrategy.LISTEN,
) -> AgentDecision:
    return AgentDecision(intent=intent, response_strategy=strategy)


class TestStrategyPolicy:
    def test_low_question_preference_applies_immediately(self):
        decision = AgentDecision(
            intent=UserIntent.VENTING,
            response_strategy=ResponseStrategy.EXPLORE,
        )
        context = AgentContext(
            user_id=1,
            message="我想继续说",
            turn_count=1,
            question_frequency="low",
        )
        assert apply_strategy_policy(decision, context).response_strategy == ResponseStrategy.LISTEN

    def test_low_question_preference_forces_listening_after_one_question(self):
        decision = AgentDecision(
            intent=UserIntent.VENTING,
            response_strategy=ResponseStrategy.EXPLORE,
        )
        context = AgentContext(
            user_id=1,
            message="继续说说",
            turn_count=3,
            consecutive_question_count=1,
            question_frequency="low",
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.LISTEN

    def test_first_venting_turn_listens_before_exploring(self):
        context = AgentContext(user_id=1, message="最近工作让我很累")
        decision = _decision(
            intent=UserIntent.VENTING,
            strategy=ResponseStrategy.SUPPORT,
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.LISTEN
        assert result.conversation_stage == ConversationStage.LISTENING

    def test_venting_after_listen_moves_to_explore(self):
        context = AgentContext(
            user_id=1,
            message="这种状态已经一周了",
            turn_count=1,
            recent_strategies=["listen"],
        )
        decision = _decision(
            intent=UserIntent.VENTING,
            strategy=ResponseStrategy.LISTEN,
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.EXPLORE
        assert result.conversation_stage == ConversationStage.EXPLORING

    def test_explicit_help_seeking_allows_support(self):
        context = AgentContext(user_id=1, message="我该怎么办", turn_count=2)
        decision = _decision(
            intent=UserIntent.HELP_SEEKING,
            strategy=ResponseStrategy.LISTEN,
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.SUPPORT

    def test_advice_is_blocked_without_help_seeking(self):
        context = AgentContext(user_id=1, message="今天发生了很多事", turn_count=2)
        decision = _decision(
            intent=UserIntent.DAILY,
            strategy=ResponseStrategy.SUPPORT,
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.LISTEN

    def test_two_question_turns_force_listening(self):
        context = AgentContext(
            user_id=1,
            message="我也不知道",
            turn_count=3,
            consecutive_question_count=2,
        )
        decision = _decision(
            intent=UserIntent.HELP_SEEKING,
            strategy=ResponseStrategy.SUPPORT,
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.LISTEN

    def test_active_strategy_does_not_repeat_three_times(self):
        context = AgentContext(
            user_id=1,
            message="还有一些事情",
            turn_count=4,
            recent_strategies=["explore", "explore"],
        )
        decision = _decision(
            intent=UserIntent.DAILY,
            strategy=ResponseStrategy.EXPLORE,
        )

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.LISTEN

    def test_revisit_requires_an_unresolved_topic(self):
        context = AgentContext(user_id=1, message="今天还好", turn_count=3)
        decision = _decision(strategy=ResponseStrategy.REVISIT)

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.LISTEN

    def test_revisit_is_kept_when_topic_exists(self):
        context = AgentContext(
            user_id=1,
            message="今天还好",
            turn_count=3,
            unresolved_topics=["工作压力"],
        )
        decision = _decision(strategy=ResponseStrategy.REVISIT)

        result = apply_strategy_policy(decision, context)

        assert result.response_strategy == ResponseStrategy.REVISIT


class TestStrategyInstruction:
    def test_listen_after_questions_explicitly_blocks_questions(self):
        decision = AgentDecision(
            response_strategy=ResponseStrategy.LISTEN,
            response_variant=2,
        )

        instruction = build_strategy_instruction(
            decision,
            consecutive_question_count=2,
            recent_assistant_replies=["你最担心什么？", "这件事从什么时候开始的？"],
        )

        assert "本轮不要使用问句" in instruction
        assert "避免使用“听起来”" in instruction
        assert "你最担心什么" in instruction

    def test_support_instruction_avoids_preaching(self):
        decision = AgentDecision(response_strategy=ResponseStrategy.SUPPORT)

        instruction = build_strategy_instruction(decision)

        assert "一到两个" in instruction
        assert "你应该" in instruction


class TestReplyRepetition:
    def test_detects_near_duplicate_reply(self):
        assert is_repetitive_reply(
            "我听见你现在承受了不少压力。先不用急着解决。",
            ["我听见你现在承受了不少压力，先不用急着解决！"],
        ) is True

    def test_allows_materially_different_reply(self):
        assert is_repetitive_reply(
            "你提到项目截止时间时，似乎最担心的是无法按时交付。",
            ["我在听，你可以慢慢说。"],
        ) is False
