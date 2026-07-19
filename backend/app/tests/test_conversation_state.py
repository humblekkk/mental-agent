"""Unit tests for conversation_state — topic classification and state tracking."""

from unittest.mock import patch

from app.services.conversation_state import (
    TOPIC_LABELS,
    ConversationState,
    _keyword_topic_hint,
    classify_topic,
    clear_state,
    get_state,
    save_state,
)


class TestKeywordTopicHint:
    def test_venting_keywords(self):
        assert _keyword_topic_hint("我好累啊压力太大了") == "venting"
        assert _keyword_topic_hint("最近好焦虑，有点崩溃") == "venting"

    def test_help_seeking_keywords(self):
        assert _keyword_topic_hint("我该怎么办") == "help_seeking"
        assert _keyword_topic_hint("你觉得我应该怎么选择") == "help_seeking"

    def test_chitchat_keywords(self):
        assert _keyword_topic_hint("哈哈好有趣") == "chitchat"

    def test_no_clear_signal(self):
        assert _keyword_topic_hint("今天天气不错") is None


class TestClassifyTopic:
    def test_returns_valid_topic(self):
        topic = classify_topic("今天工作好累压力好大")
        assert topic in TOPIC_LABELS

    def test_daily_default(self):
        topic = classify_topic("今天吃了饭")
        assert topic in ("daily", "chitchat")  # May be classified as either


class TestConversationState:
    def test_new_state_defaults(self):
        clear_state(1)
        state = get_state(1)
        assert state.user_id == 1
        assert state.turn_count == 0
        assert state.current_topic == "daily"
        assert len(state.turns) == 0
        assert len(state.unresolved_topics) == 0
        assert len(state.recent_strategies) == 0
        assert state.consecutive_question_count == 0

    def test_persisted_state_restores_after_cache_loss(self, db):
        state = get_state(20, db)
        state.record_turn(
            "最近工作压力很大",
            "这一段确实不容易。",
            "stress",
            1,
            topic="venting",
            strategy="listen",
            stage="listening",
        )
        save_state(db, state)
        db.commit()
        clear_state(20)

        restored = get_state(20, db)

        assert restored.turn_count == 1
        assert restored.current_topic == "venting"
        assert restored.conversation_stage == "listening"
        assert list(restored.recent_strategies) == ["listen"]
        assert restored.turns[-1].content_preview == "这一段确实不容易。"

    def test_topic_outcomes_are_persisted(self, db):
        state = get_state(21, db)
        state.record_turn("工作压力好大", "我先陪你理一理。", "stress", 1, topic="venting")
        state.record_turn("今天先聊点别的", "好。", "neutral", 0, topic="daily")
        assert list(state.unresolved_topics) == ["工作压力好大"]

        state.record_turn("这个不想聊，别再提了", "好，我们不再提。", "neutral", 0, topic="daily")
        save_state(db, state)
        db.commit()
        restored = get_state(21, db)

        assert list(restored.unresolved_topics) == []
        assert restored.topics[-1].status == "avoided"

    def test_expired_persisted_session_keeps_open_topics(self, db):
        from datetime import datetime, timedelta

        state = get_state(22, db)
        state.record_turn("最近很焦虑", "我在听。", "stress", 1, topic="venting")
        state.record_turn("先说点别的", "好。", "neutral", 0, topic="daily")
        state.last_active = datetime.now() - timedelta(hours=3)
        save_state(db, state)
        db.commit()

        restored = get_state(22, db)

        assert restored.turn_count == 0
        assert len(restored.turns) == 0
        assert list(restored.unresolved_topics) == ["最近很焦虑"]

    def test_bootstraps_state_from_existing_conversation_history(self, db):
        from app.models.conversation import Conversation

        db.add_all([
            Conversation(user_id=23, role="user", content="最近工作压力好大", emotion="stress", risk_level=1),
            Conversation(
                user_id=23,
                role="assistant",
                content="我在听。",
                emotion="stress",
                risk_level=1,
                agent_strategy="listen",
            ),
        ])
        db.commit()

        restored = get_state(23, db)

        assert restored.turn_count == 1
        assert restored.current_topic == "venting"
        assert restored.conversation_stage == "listening"
        assert list(restored.recent_strategies) == ["listen"]

    def test_record_turn_increments_count(self):
        clear_state(2)
        state = get_state(2)
        state.record_turn("你好", "你好！", "neutral", 0)
        assert state.turn_count == 1
        state.record_turn("我有点累", "怎么啦？", "stress", 1)
        assert state.turn_count == 2

    def test_build_context_includes_turn_count(self):
        clear_state(3)
        state = get_state(3)
        state.record_turn("你好", "你好！", "neutral", 0)
        ctx = state.build_context()
        assert "第 1 轮" in ctx
        assert "【对话状态】" in ctx

    def test_topic_switch(self):
        clear_state(4)
        state = get_state(4)
        state.record_turn("压力好大", "我能理解...", "stress", 1)
        assert state.current_topic == "venting"

    @patch("app.services.conversation_state.classify_topic")
    def test_record_turn_reuses_agent_topic(self, mock_classify):
        clear_state(8)
        state = get_state(8)

        state.record_turn(
            "我想听听你的建议",
            "我们可以一起看看。",
            "stress",
            1,
            topic="help_seeking",
        )

        assert state.current_topic == "help_seeking"
        mock_classify.assert_not_called()

    def test_session_expiry(self):
        from datetime import datetime, timedelta

        clear_state(5)
        state = get_state(5)
        state.last_active = datetime.now() - timedelta(hours=3)
        state2 = get_state(5)
        assert state2.turn_count == 0  # Fresh session

    def test_clear_state(self):
        clear_state(6)
        state = get_state(6)
        state.record_turn("test", "reply", "neutral", 0)
        clear_state(6)
        state2 = get_state(6)
        assert state2.turn_count == 0

    def test_turns_capped(self):
        clear_state(7)
        state = get_state(7)
        for i in range(15):
            state.record_turn(f"msg{i}", f"reply{i}", "neutral", 0)
        # Max 10 turns stored (each record_turn adds 2 entries: user + assistant)
        assert len(state.turns) <= 10

    def test_tracks_recent_strategy_and_question_streak(self):
        clear_state(9)
        state = get_state(9)

        state.record_turn(
            "我有点累",
            "最累的是哪一部分？",
            "stress",
            1,
            topic="venting",
            strategy="explore",
        )
        state.record_turn(
            "主要是工作",
            "这种情况持续多久了？",
            "stress",
            1,
            topic="venting",
            strategy="clarify",
        )

        assert list(state.recent_strategies) == ["explore", "clarify"]
        assert state.consecutive_question_count == 2

        state.record_turn(
            "一周左右",
            "这一周你确实承受了不少。",
            "stress",
            1,
            topic="venting",
            strategy="listen",
        )
        assert state.consecutive_question_count == 0
