"""Memory service — CRUD, keyword retrieval, and LLM-powered extraction."""

import json
import logging
import re

from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session

from app.models.memory import Memory
from app.services.embedding_service import embedding_service
from app.services.llm_service import llm_client
from app.services.prompts import MEMORY_EXTRACTION_PROMPT

logger = logging.getLogger(__name__)

MEMORY_META = {
    "profile": {"label": "用户画像", "color": "purple"},
    "preference": {"label": "用户偏好", "color": "green"},
    "experience": {"label": "重要经历", "color": "blue"},
    "issue": {"label": "长期困扰", "color": "orange"},
    "pattern": {"label": "情绪模式", "color": "purple"},
}

# ── Common Chinese stop-words (filtered during keyword extraction) ─
_STOP_WORDS: set[str] = {
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "他", "她", "它", "们", "那", "些",
    "什么", "怎么", "如何", "为什么", "可以", "这个", "那个", "还是",
    "但", "但是", "因为", "所以", "如果", "虽然", "而且", "然后", "吧",
    "吗", "呢", "啊", "哦", "嗯", "哈", "嘛", "呀", "啦", "哇", "唉",
    "觉得", "感觉", "想", "知道", "可能", "应该", "真的", "有点",
    "比较", "非常", "特别", "最", "更", "还", "再", "又", "才", "刚",
    "已经", "正在", "将", "要", "能", "可以", "会", "得", "让", "被",
    "把", "从", "对", "向", "跟", "给", "为", "以", "关于",
}


def _tokenize_chinese(text: str) -> list[str]:
    """Simple keyword extraction for Chinese text.

    Splits on punctuation/whitespace, filters short tokens and stop-words.
    Returns unique meaningful tokens.
    """
    # Split on non-Chinese/non-alphanumeric characters
    raw = re.split(r'[，。！？、；：""''（）\s…—\-,\.!\?;:\s]+', text)
    tokens: list[str] = []
    for token in raw:
        token = token.strip()
        if len(token) >= 2 and token not in _STOP_WORDS:
            tokens.append(token)
    # Deduplicate while preserving order
    seen: set[str] = set()
    result: list[str] = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            result.append(t)
    return result


# ── Serialization ───────────────────────────────────────────────

def serialize_memory(memory: Memory) -> dict[str, object]:
    meta = MEMORY_META.get(memory.type, {"label": memory.type, "color": "purple"})
    return {
        "id": memory.id,
        "user_id": memory.user_id,
        "type": memory.type,
        "label": meta["label"],
        "content": memory.content,
        "note": memory.note or "",
        "importance": memory.importance,
        "updated_at": memory.updated_at.isoformat(sep=" ") if memory.updated_at else "",
        "updatedAt": memory.updated_at.isoformat(sep=" ") if memory.updated_at else "",
        "color": meta["color"],
    }


# ── Basic CRUD ──────────────────────────────────────────────────

def list_memories(
    db: Session,
    *,
    user_id: int,
    memory_type: str | None = None,
    keyword: str | None = None,
    limit: int = 100,
) -> list[Memory]:
    stmt = select(Memory).where(Memory.user_id == user_id, Memory.is_deleted.is_(False))
    if memory_type and memory_type != "all":
        stmt = stmt.where(Memory.type == memory_type)
    if keyword:
        pattern = f"%{keyword}%"
        stmt = stmt.where(or_(Memory.content.like(pattern), Memory.note.like(pattern)))
    stmt = stmt.order_by(desc(Memory.importance), desc(Memory.updated_at)).limit(limit)
    return list(db.scalars(stmt))


def get_memory(db: Session, *, memory_id: int, user_id: int | None = None) -> Memory | None:
    stmt = select(Memory).where(Memory.id == memory_id, Memory.is_deleted.is_(False))
    if user_id is not None:
        stmt = stmt.where(Memory.user_id == user_id)
    return db.scalar(stmt)


# ── Memory Retrieval (semantic + keyword hybrid) ────────────────

# ── Time Decay ──────────────────────────────────────────────────

def _time_decay(memory: Memory) -> float:
    """Compute a time-based decay factor for memory importance.

    Memories older than 6 months decay to at most 50% weight.
    Recent memories (within 1 day) keep full weight.
    """
    from datetime import datetime
    created = getattr(memory, 'created_at', None)
    if created is None:
        return 1.0
    days = max(0, (datetime.now() - created).days)
    # Linear decay: 1.0 at day 0 → 0.5 at day 180
    return 1.0 - min(0.5, days / 180.0)


def retrieve_relevant_memories(
    db: Session,
    *,
    user_id: int,
    message: str,
    limit: int = 5,
) -> list[Memory]:
    """Retrieve memories relevant to the user's current message.

    Strategy:
    1. If embedding service is available → semantic (cosine similarity) retrieval.
       Memories without embedding fall back to keyword scoring.
    2. Otherwise → keyword-overlap scoring (importance × matched-token-count).
    3. If no matches from either path → return top memories by importance.
    """
    all_memories = list_memories(db, user_id=user_id, limit=200)
    if not all_memories:
        return []

    # ── Semantic path ───────────────────────────────────────────
    if embedding_service.available:
        query_vec = embedding_service.encode(message)
        if query_vec is not None:
            return _semantic_retrieval(all_memories, query_vec, message, limit)

    # ── Keyword fallback ────────────────────────────────────────
    return _keyword_retrieval(all_memories, message, limit)


def _semantic_retrieval(
    memories: list[Memory],
    query_vec: list[float],
    message: str,
    limit: int,
) -> list[Memory]:
    """Retrieve memories using cosine similarity of embeddings."""
    scored: list[tuple[float, Memory]] = []
    keywords = _tokenize_chinese(message)

    for mem in memories:
        if mem.embedding:
            sim = embedding_service.cosine_similarity(query_vec, mem.embedding)
            # Weight: similarity × importance × time_decay
            score = sim * (mem.importance / 5.0) * _time_decay(mem)
            scored.append((score, mem))
        elif keywords:
            # Fallback for old memories without embedding
            content_lower = mem.content.lower()
            match_count = sum(1 for kw in keywords if kw.lower() in content_lower)
            if match_count > 0:
                scored.append((match_count * mem.importance * 0.1, mem))

    scored.sort(key=lambda x: x[0], reverse=True)

    if scored:
        return [m for _, m in scored[:limit]]

    # No embedding matches — fall back to keyword
    return _keyword_retrieval(memories, message, limit)


def _keyword_retrieval(
    memories: list[Memory],
    message: str,
    limit: int,
) -> list[Memory]:
    """Retrieve memories using keyword-overlap scoring."""
    keywords = _tokenize_chinese(message)
    if not keywords:
        return memories[:limit]

    scored: list[tuple[int, Memory]] = []
    for mem in memories:
        content_lower = mem.content.lower()
        match_count = sum(1 for kw in keywords if kw.lower() in content_lower)
        if match_count > 0:
            scored.append((match_count * mem.importance * _time_decay(mem), mem))

    scored.sort(key=lambda x: x[0], reverse=True)

    if scored:
        return [m for _, m in scored[:limit]]

    return memories[:limit]


# ── Embedding Generation ────────────────────────────────────────

def _generate_embedding(memory: Memory, db: Session) -> None:
    """Generate and persist embedding for a single memory.

    Called after memory creation/update. Failures are silent —
    retrieval falls back to keyword matching.
    """
    if not embedding_service.available:
        return
    vec = embedding_service.encode(memory.content)
    if vec is None:
        return
    try:
        import json
        memory.embedding = json.dumps(vec)
        db.commit()
        logger.debug("Embedding saved for memory %d", memory.id)
    except Exception as exc:
        logger.warning("Failed to persist embedding for memory %d: %s", memory.id, exc)


# ── LLM Extraction ──────────────────────────────────────────────

def extract_memories_with_llm(conversation_text: str) -> list[dict[str, object]]:
    """Use LLM to extract structured memories from a conversation turn.

    Returns a list of memory dicts with keys: type, content, importance.
    Returns empty list if LLM is unavailable or parsing fails.
    """
    if not llm_client.available:
        logger.debug("LLM not available — skipping memory extraction")
        return []

    prompt = MEMORY_EXTRACTION_PROMPT.format(conversation=conversation_text)

    try:
        response = llm_client.chat(
            [{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=512,
        )
        return _parse_memory_json(response)
    except Exception as exc:
        logger.error("Memory extraction failed: %s", exc)
        return []


def _parse_memory_json(raw: str) -> list[dict[str, object]]:
    """Robust JSON parser for LLM memory extraction output.

    Handles:
    - Pure JSON array: [{"type": ..., "content": ..., "importance": ...}]
    - Object-wrapped: {"memories": [...]}
    - Markdown-fenced JSON
    """
    # Strip markdown code fences if present
    cleaned = re.sub(r'^```(?:json)?\s*\n?', '', raw.strip())
    cleaned = re.sub(r'\n?```\s*$', '', cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to extract JSON array from text
        match = re.search(r'\[.*\]', cleaned, re.DOTALL)
        if not match:
            logger.warning("No JSON array found in memory extraction response")
            return []
        try:
            result = json.loads(match.group())
        except json.JSONDecodeError as exc:
            logger.warning("Failed to parse extracted JSON: %s", exc)
            return []

    # Normalize: wrap single object as list
    if isinstance(result, dict):
        if "memories" in result:
            result = result["memories"]
        else:
            result = [result]

    if not isinstance(result, list):
        return []

    # Validate each entry
    validated: list[dict[str, object]] = []
    for item in result:
        if not isinstance(item, dict):
            continue
        mem_type = str(item.get("type", "")).strip()
        content = str(item.get("content", "")).strip()
        if mem_type not in MEMORY_META:
            logger.debug("Skipping memory with unknown type: %s", mem_type)
            continue
        if not content or len(content) < 4:
            continue
        importance = int(item.get("importance", 3))
        importance = max(1, min(5, importance))  # clamp 1-5
        validated.append({
            "type": mem_type,
            "content": content,
            "importance": importance,
        })

    # Cap at 3 memories per extraction
    return validated[:3]


# ── Batch Save with Dedup ───────────────────────────────────────

def save_extracted_memories(
    db: Session,
    *,
    user_id: int,
    memories: list[dict[str, object]],
    source_conversation_id: int | None = None,
) -> list[Memory]:
    """Save extracted memories to DB with deduplication.

    Dedup strategy: exact content match → update importance if higher.
    Returns the list of newly created Memory objects.
    """
    saved: list[Memory] = []
    for mem_data in memories:
        mem_type = str(mem_data.get("type", "experience"))
        content = str(mem_data.get("content", ""))
        importance = int(mem_data.get("importance", 3))

        # Check for existing memory with same content
        existing = db.scalar(
            select(Memory).where(
                Memory.user_id == user_id,
                Memory.content == content,
                Memory.is_deleted.is_(False),
            )
        )

        if existing is not None:
            # Boost importance if the new extraction rates it higher
            if importance > existing.importance:
                existing.importance = importance
                db.commit()
            continue

        memory = Memory(
            user_id=user_id,
            type=mem_type,
            content=content,
            importance=importance,
            source_conversation_id=source_conversation_id,
        )
        db.add(memory)
        saved.append(memory)

    if saved:
        db.commit()
        for m in saved:
            db.refresh(m)
            _generate_embedding(m, db)
        logger.info("Saved %d new memories for user %d", len(saved), user_id)

    return saved
