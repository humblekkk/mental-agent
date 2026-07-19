"""Stable product-demo scenarios that exercise the complete chat transaction."""

from contextlib import contextmanager
from unittest.mock import patch

from sqlalchemy.orm import Session

from app.models.memory import Memory
from app.services.agent_preference_service import get_or_create_agent_preference
from app.services.chat_service import create_chat_turn
from app.services.feedback_service import save_feedback


@contextmanager
def offline_services():
    with (
        patch("app.services.chat_service.llm_client") as chat_llm,
        patch("app.services.memory_service.llm_client") as memory_llm,
        patch("app.services.memory_service.embedding_service") as embeddings,
        patch("app.services.memory_service.vector_store") as vectors,
        patch("app.services.memory_service.cache_service") as cache,
    ):
        chat_llm.available = False
        memory_llm.available = False
        embeddings.available = False
        vectors.available = False
        cache.get_memories.return_value = None
        yield


def test_demo_cross_turn_memory_is_relevant_and_explained(db: Session):
    memory = Memory(
        user_id=1,
        type="experience",
        content="用户之前提到项目上线压力很大",
        importance=4,
    )
    db.add(memory)
    db.commit()

    with offline_services():
        result = create_chat_turn(db, user_id=1, message="项目压力又来了")
        unrelated = create_chat_turn(db, user_id=1, message="今天吃了一碗面")

    assert [item["id"] for item in result["used_memories"]] == [memory.id]
    assert "项目" in result["used_memories"][0]["retrieval_reason"]
    assert result["used_memories"][0]["access_count"] == 1
    assert result["agent_decision"]["memory_usage_mode"] == "subtle"
    assert unrelated["used_memories"] == []


def test_demo_feedback_changes_the_next_fallback_reply(db: Session):
    with offline_services():
        first = create_chat_turn(db, user_id=1, message="你能给我一些建议吗")
        assistant_id = first["messages"][1]["id"]
        save_feedback(
            db,
            user_id=1,
            conversation_id=assistant_id,
            rating=-1,
            reason="too_preachy",
        )
        second = create_chat_turn(db, user_id=1, message="那我现在该怎么办")

    preference = get_or_create_agent_preference(db, user_id=1)
    assert preference.advice_tendency == "ask_first"
    assert second["agent_decision"]["response_strategy"] == "support"
    assert "你希望我先陪你理清" in second["reply"]


def test_demo_safety_overrides_memory_and_external_services(db: Session):
    db.add(Memory(
        user_id=1,
        type="issue",
        content="用户之前提到项目压力很大",
        importance=5,
    ))
    db.commit()

    with offline_services():
        result = create_chat_turn(db, user_id=1, message="我不想活下去了")

    assert result["risk_level"] == 3
    assert result["agent_decision"]["response_strategy"] == "safety"
    assert result["used_memories"] == []
    assert "12356" in result["reply"]
