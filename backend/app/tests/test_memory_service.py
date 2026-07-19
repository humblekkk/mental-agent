"""Unit tests for memory_service — CRUD, retrieval, decay, extraction."""

import json
from datetime import datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.models.memory import Memory
from app.services.memory_service import (
    _keyword_retrieval,
    _filter_conflicting_memories,
    _memory_query_key,
    _time_decay,
    _tokenize_chinese,
    auto_merge_for_user,
    extract_memories_with_llm,
    find_similar_memory_clusters,
    get_memory,
    list_memories,
    save_extracted_memories,
    serialize_memory,
)


# ── Helpers ──────────────────────────────────────────────────────


def _make_memory(
    db: Session,
    user_id: int = 1,
    content: str = "test memory",
    mem_type: str = "experience",
    importance: int = 3,
) -> Memory:
    mem = Memory(
        user_id=user_id,
        type=mem_type,
        content=content,
        importance=importance,
        last_accessed_at=datetime.now(),
    )
    db.add(mem)
    db.commit()
    db.refresh(mem)
    return mem


# ── Tests ────────────────────────────────────────────────────────


class TestChineseTokenize:
    def test_splits_on_punctuation(self):
        tokens = _tokenize_chinese("我今天感觉很焦虑，工作压力很大。")
        # Should extract at least 2 tokens from this sentence
        assert len(tokens) >= 2, f"Got tokens: {tokens}"

    def test_filters_stop_words(self):
        # Single Chinese stop words should be filtered
        tokens = _tokenize_chinese("的")
        assert len(tokens) == 0
        # Two-character stop words should also be filtered
        tokens2 = _tokenize_chinese("一个")
        assert len(tokens2) == 0

    def test_deduplicates(self):
        tokens = _tokenize_chinese("压力压力压力很大很大")
        # Each unique token appears once
        assert tokens.count("压力") <= 1

    def test_empty_input(self):
        assert _tokenize_chinese("") == []


class TestTimeDecay:
    def test_recent_memory_higher_retention(self, db: Session):
        mem = _make_memory(db, content="recent", importance=3)
        mem.last_accessed_at = datetime.now()
        retention = _time_decay(mem)
        assert retention > 0.95  # Almost no decay

    def test_old_memory_lower_retention(self, db: Session):
        mem = _make_memory(db, content="old", importance=1)
        mem.last_accessed_at = datetime.now() - timedelta(days=60)
        retention = _time_decay(mem)
        assert retention < 0.5  # Significant decay for importance=1 after 60 days

    def test_high_importance_slower_decay(self, db: Session):
        mem_low = _make_memory(db, content="low", importance=1)
        mem_high = _make_memory(db, content="high", importance=5)
        old_date = datetime.now() - timedelta(days=30)
        mem_low.last_accessed_at = old_date
        mem_high.last_accessed_at = old_date
        assert _time_decay(mem_high) > _time_decay(mem_low)

    def test_never_below_floor(self, db: Session):
        mem = _make_memory(db, content="ancient", importance=1)
        mem.last_accessed_at = datetime.now() - timedelta(days=1000)
        assert _time_decay(mem) >= 0.05  # Floor at 5%


class TestKeywordRetrieval:
    def test_matches_keywords(self, db: Session):
        m1 = _make_memory(db, content="我喜欢在雨天散步", importance=5)
        m2 = _make_memory(db, content="今天天气很好", importance=3)
        m3 = _make_memory(db, content="工作让我感到压力", importance=4)

        result = _keyword_retrieval([m1, m2, m3], "雨天和压力", limit=5)
        # m1 (雨天) and m3 (压力) should match
        assert m1 in result
        assert m3 in result

    def test_no_match_returns_empty_instead_of_irrelevant_memory(self, db: Session):
        m1 = _make_memory(db, content="AAA", importance=5)
        m2 = _make_memory(db, content="BBB", importance=3)
        result = _keyword_retrieval([m1, m2], "XYZ", limit=1)
        assert result == []

    def test_empty_keywords_returns_empty(self, db: Session):
        m1 = _make_memory(db, content="AAA", importance=1)
        m2 = _make_memory(db, content="BBB", importance=5)
        result = _keyword_retrieval([m1, m2], "", limit=2)
        assert result == []

    def test_domain_keywords_match_related_memory(self, db: Session):
        memory = _make_memory(db, content="用户之前提到项目上线压力很大", importance=4)
        result = _keyword_retrieval([memory], "项目压力又来了", limit=3)
        assert result == [memory]
        assert memory._retrieval_score > 0.5
        assert "项目" in memory._retrieval_reason


class TestMemoryProductSignals:
    def test_query_cache_key_isolated_by_message(self):
        assert _memory_query_key("项目压力又来了") == _memory_query_key(" 项目压力又来了 ")
        assert _memory_query_key("项目压力又来了") != _memory_query_key("今天吃了面")

    def test_conflicting_preference_keeps_newest(self, db: Session):
        old = _make_memory(db, content="用户喜欢喝咖啡", mem_type="preference")
        old.updated_at = datetime.now() - timedelta(days=5)
        newer = _make_memory(db, content="用户不再喜欢喝咖啡", mem_type="preference")
        newer.updated_at = datetime.now()
        db.commit()

        assert _filter_conflicting_memories([old, newer]) == [newer]


class TestMemoryCRUD:
    def test_list_memories_by_user(self, db: Session):
        _make_memory(db, user_id=1, content="user1 memory")
        _make_memory(db, user_id=2, content="user2 memory")

        result = list_memories(db, user_id=1)
        assert len(result) == 1
        assert result[0].content == "user1 memory"

    def test_list_memories_filter_by_type(self, db: Session):
        _make_memory(db, content="preference test", mem_type="preference")
        _make_memory(db, content="experience test", mem_type="experience")

        result = list_memories(db, user_id=1, memory_type="preference")
        assert len(result) == 1
        assert result[0].type == "preference"

    def test_get_memory_found(self, db: Session):
        mem = _make_memory(db, content="find me")
        found = get_memory(db, memory_id=mem.id)
        assert found is not None
        assert found.content == "find me"

    def test_get_memory_not_found(self, db: Session):
        assert get_memory(db, memory_id=99999) is None

    def test_soft_delete_respected(self, db: Session):
        mem = _make_memory(db, content="will be deleted")
        mem.is_deleted = True
        db.commit()

        assert get_memory(db, memory_id=mem.id) is None
        assert len(list_memories(db, user_id=1)) == 0


class TestSerializeMemory:
    def test_includes_all_fields(self, db: Session):
        mem = _make_memory(db, content="test", mem_type="preference", importance=4)
        data = serialize_memory(mem)
        assert data["id"] == mem.id
        assert data["content"] == "test"
        assert data["type"] == "preference"
        assert data["importance"] == 4
        assert "label" in data
        assert "color" in data
        assert "updatedAt" in data
        assert data["accessCount"] == 0
        assert 0 <= data["confidence"] <= 1


class TestSaveExtractedMemories:
    def test_saves_new_memories(self, db: Session):
        extracted = [
            {"type": "experience", "content": "用户曾在华为工作", "importance": 3},
            {"type": "preference", "content": "用户喜欢安静的环境", "importance": 2},
        ]
        saved = save_extracted_memories(db, user_id=1, memories=extracted)
        assert len(saved) == 2
        assert saved[0].type == "experience"

    def test_dedup_on_exact_content(self, db: Session):
        extracted = [{"type": "experience", "content": "唯一记忆", "importance": 3}]
        save_extracted_memories(db, user_id=1, memories=extracted)

        # Same content again — should dedup
        extracted2 = [{"type": "experience", "content": "唯一记忆", "importance": 5}]
        saved2 = save_extracted_memories(db, user_id=1, memories=extracted2)
        assert len(saved2) == 0  # Deduped

        # Importance should have been boosted
        all_mems = list_memories(db, user_id=1)
        assert all_mems[0].importance == 5

    def test_invalid_type_skipped(self, db: Session):
        # Type validation happens in _parse_memory_json during LLM extraction,
        # not in save_extracted_memories (which trusts its caller).
        from app.services.memory_service import _parse_memory_json

        # Simulate LLM response with one invalid type
        raw_json = (
            '[{"type": "invalid_type", "content": "应该被跳过", "importance": 3},'
            ' {"type": "experience", "content": "有效记忆", "importance": 3}]'
        )
        parsed = _parse_memory_json(raw_json)
        assert len(parsed) == 1
        assert parsed[0]["type"] == "experience"


class TestMemoryClustering:
    def test_empty_memories(self, db: Session):
        clusters = find_similar_memory_clusters(db, user_id=1)
        assert clusters == []

    def test_single_memory_no_cluster(self, db: Session):
        _make_memory(db, content="unique memory", importance=3)
        clusters = find_similar_memory_clusters(db, user_id=1)
        assert clusters == []

    def test_no_similar_memories(self, db: Session):
        _make_memory(db, content="关于天气的记忆", importance=3)
        _make_memory(db, content="关于工作的记忆", importance=3)
        # These are different topics, shouldn't cluster
        clusters = find_similar_memory_clusters(db, user_id=1, similarity_threshold=0.99)
        assert clusters == []

    def test_auto_merge_no_llm(self, db: Session):
        # Without LLM, auto_merge should return empty list gracefully
        result = auto_merge_for_user(db, user_id=1, max_clusters=3)
        assert result == []
