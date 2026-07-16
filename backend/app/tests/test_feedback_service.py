"""Unit tests for feedback service."""

import pytest
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.feedback import Feedback
from app.services.agent_preference_service import get_or_create_agent_preference, reset_agent_preference
from app.services.feedback_service import (
    get_feedback_summary,
    save_feedback,
)


class TestSaveFeedback:
    def test_save_new_feedback(self, db: Session):
        """Creating new feedback for an assistant message."""
        conv = Conversation(
            user_id=1,
            role="assistant",
            content="Hello, how can I help?",
            emotion="neutral",
            emotion_score=0.3,
            risk_level=0,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

        fb = save_feedback(db, user_id=1, conversation_id=conv.id, rating=1)
        assert fb.id is not None
        assert fb.rating == 1
        assert fb.conversation_id == conv.id
        assert fb.user_id == 1

    def test_upsert_overwrites_previous_rating(self, db: Session):
        """Re-rating the same conversation overwrites previous rating."""
        conv = Conversation(
            user_id=1,
            role="assistant",
            content="Hi there",
            emotion="neutral",
            emotion_score=0.3,
            risk_level=0,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

        fb1 = save_feedback(db, user_id=1, conversation_id=conv.id, rating=1)
        fb2 = save_feedback(db, user_id=1, conversation_id=conv.id, rating=-1)
        assert fb1.id == fb2.id  # same row updated
        assert fb2.rating == -1

        # Verify only one row exists
        count = db.query(Feedback).filter(
            Feedback.user_id == 1,
            Feedback.conversation_id == conv.id,
        ).count()
        assert count == 1

    def test_rejects_non_assistant_conversation(self, db: Session):
        """Cannot rate user messages — only assistant messages."""
        conv = Conversation(
            user_id=1,
            role="user",
            content="Hello",
            emotion="neutral",
            emotion_score=0.3,
            risk_level=0,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

        with pytest.raises(ValueError, match="not an assistant message"):
            save_feedback(db, user_id=1, conversation_id=conv.id, rating=1)

    def test_rejects_nonexistent_conversation(self, db: Session):
        """Rating a conversation that doesn't exist raises error."""
        with pytest.raises(ValueError, match="not found"):
            save_feedback(db, user_id=1, conversation_id=99999, rating=1)

    def test_save_feedback_negative_rating(self, db: Session):
        """Saving a thumbs-down rating."""
        conv = Conversation(
            user_id=1,
            role="assistant",
            content="Some reply",
            emotion="neutral",
            emotion_score=0.3,
            risk_level=0,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

        fb = save_feedback(db, user_id=1, conversation_id=conv.id, rating=-1)
        assert fb.rating == -1

    def test_rejects_other_users_conversation(self, db: Session):
        conv = Conversation(user_id=2, role="assistant", content="private reply", risk_level=0)
        db.add(conv)
        db.commit()
        with pytest.raises(ValueError, match="not found"):
            save_feedback(db, user_id=1, conversation_id=conv.id, rating=1)

    def test_zero_rating_removes_feedback(self, db: Session):
        conv = Conversation(user_id=1, role="assistant", content="reply", risk_level=0)
        db.add(conv)
        db.commit()
        save_feedback(db, user_id=1, conversation_id=conv.id, rating=1)
        assert save_feedback(db, user_id=1, conversation_id=conv.id, rating=0) is None
        assert db.query(Feedback).count() == 0

    def test_negative_reason_updates_agent_preference(self, db: Session):
        conv = Conversation(
            user_id=1, role="assistant", content="reply", risk_level=0, agent_strategy="support"
        )
        db.add(conv)
        db.commit()
        save_feedback(
            db, user_id=1, conversation_id=conv.id, rating=-1, reason="too_preachy"
        )
        preference = get_or_create_agent_preference(db, user_id=1)
        assert preference.advice_tendency == "ask_first"
        assert preference.strategy_weights == {"support": -0.2}
        assert preference.negative_feedback_count == 1

    def test_reset_ignores_previous_learning(self, db: Session):
        conv = Conversation(
            user_id=1, role="assistant", content="reply", risk_level=0, agent_strategy="explore"
        )
        db.add(conv)
        db.commit()
        save_feedback(db, user_id=1, conversation_id=conv.id, rating=-1, reason="too_many_questions")
        preference = reset_agent_preference(db, user_id=1)
        assert preference.question_frequency == "balanced"
        assert preference.strategy_weights == {}
        assert preference.negative_feedback_count == 0


class TestFeedbackSummary:
    def test_empty_summary(self, db: Session):
        """Summary returns zeros when no feedback exists."""
        summary = get_feedback_summary(db, user_id=1)
        assert summary["total"] == 0
        assert summary["thumbs_up"] == 0
        assert summary["thumbs_down"] == 0
        assert summary["recent_low_rated"] == []

    def test_summary_with_mixed_feedback(self, db: Session):
        """Summary correctly counts thumbs up and down across conversations."""
        conv1 = Conversation(
            user_id=1, role="assistant", content="reply 1",
            emotion="neutral", emotion_score=0.3, risk_level=0,
        )
        conv2 = Conversation(
            user_id=1, role="assistant", content="reply 2",
            emotion="neutral", emotion_score=0.3, risk_level=0,
        )
        conv3 = Conversation(
            user_id=1, role="assistant", content="reply 3",
            emotion="neutral", emotion_score=0.3, risk_level=0,
        )
        db.add_all([conv1, conv2, conv3])
        db.commit()
        db.refresh(conv1)
        db.refresh(conv2)
        db.refresh(conv3)

        save_feedback(db, user_id=1, conversation_id=conv1.id, rating=1)
        save_feedback(db, user_id=1, conversation_id=conv2.id, rating=1)
        save_feedback(db, user_id=1, conversation_id=conv3.id, rating=-1)

        summary = get_feedback_summary(db, user_id=1)
        assert summary["total"] == 3
        assert summary["thumbs_up"] == 2
        assert summary["thumbs_down"] == 1

    def test_recent_low_rated_includes_preview(self, db: Session):
        """Low-rated items include content preview."""
        conv = Conversation(
            user_id=1, role="assistant",
            content="A" * 200,  # > 100 chars, preview should truncate
            emotion="neutral", emotion_score=0.3, risk_level=0,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

        save_feedback(db, user_id=1, conversation_id=conv.id, rating=-1)

        summary = get_feedback_summary(db, user_id=1)
        assert summary["thumbs_down"] == 1
        assert len(summary["recent_low_rated"]) == 1
        # Preview should be truncated to 100 chars
        assert len(summary["recent_low_rated"][0]["content_preview"]) == 100
        assert summary["recent_low_rated"][0]["conversation_id"] == conv.id

    def test_summary_scoped_to_user(self, db: Session):
        """Summary only returns data for the specified user."""
        conv_u1 = Conversation(
            user_id=1, role="assistant", content="for user 1",
            emotion="neutral", emotion_score=0.3, risk_level=0,
        )
        conv_u2 = Conversation(
            user_id=2, role="assistant", content="for user 2",
            emotion="neutral", emotion_score=0.3, risk_level=0,
        )
        db.add_all([conv_u1, conv_u2])
        db.commit()
        db.refresh(conv_u1)
        db.refresh(conv_u2)

        save_feedback(db, user_id=1, conversation_id=conv_u1.id, rating=1)
        save_feedback(db, user_id=2, conversation_id=conv_u2.id, rating=-1)

        summary = get_feedback_summary(db, user_id=1)
        assert summary["total"] == 1
        assert summary["thumbs_up"] == 1
        assert summary["thumbs_down"] == 0
