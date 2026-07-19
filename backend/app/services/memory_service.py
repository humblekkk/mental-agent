"""Memory service — CRUD, keyword retrieval, and LLM-powered extraction."""

import hashlib
import json
import math
import re
from datetime import datetime
from difflib import SequenceMatcher

from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session

from app.models.memory import Memory
from app.services.cache_service import cache_service
from app.services.embedding_service import embedding_service
from app.services.llm_service import llm_client
from app.services.prompts import MEMORY_EXTRACTION_PROMPT
from app.core.logging_config import get_logger
from app.services.vector_store import vector_store

logger = get_logger(__name__)

MEMORY_META = {
    "profile": {"label": "用户画像", "color": "purple"},
    "preference": {"label": "用户偏好", "color": "green"},
    "experience": {"label": "重要经历", "color": "blue"},
    "issue": {"label": "长期困扰", "color": "orange"},
    "pattern": {"label": "情绪模式", "color": "purple"},
}


SEMANTIC_RELEVANCE_THRESHOLD = 0.55


def _memory_query_key(message: str) -> str:
    normalized = re.sub(r"\s+", "", message.strip().lower())
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:16]


def _cache_memories(user_id: int, message: str, memories: list[Memory]) -> None:
    """Cache serialised memories for rapid retrieval in subsequent turns."""
    try:
        serialized = [serialize_memory(m) for m in memories]
        cache_service.set_memories(user_id, serialized, _memory_query_key(message))
    except Exception:
        pass  # Cache is best-effort, never block the main flow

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

_DOMAIN_KEYWORDS = (
    "工作", "项目", "任务", "领导", "同事", "加班", "考试", "复习", "学习",
    "家人", "父母", "朋友", "关系", "争吵", "睡眠", "失眠", "焦虑", "压力",
    "孤独", "选择", "学校", "周末", "咖啡", "运动", "搬家", "离职", "面试",
)


def _tokenize_chinese(text: str) -> list[str]:
    """Simple keyword extraction for Chinese text.

    Splits on punctuation/whitespace, filters short tokens and stop-words.
    Returns unique meaningful tokens.
    """
    # Split on non-Chinese/non-alphanumeric characters
    text = re.sub(r"(?<=[\u4e00-\u9fff])[和与及](?=[\u4e00-\u9fff])", " ", text)
    raw = re.split(r'[，。！？、；：“”‘’（）…—\s,.!?;:\-]+', text)
    tokens: list[str] = []
    tokens.extend(keyword for keyword in _DOMAIN_KEYWORDS if keyword in text)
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
    access_count = int(getattr(memory, "access_count", 0) or 0)
    retention = _time_decay(memory)
    confidence = min(1.0, (0.45 + memory.importance * 0.08 + min(access_count, 5) * 0.03) * retention)
    last_accessed_at = getattr(memory, "last_accessed_at", None)
    return {
        "id": memory.id,
        "user_id": memory.user_id,
        "type": memory.type,
        "label": meta["label"],
        "content": memory.content,
        "note": memory.note or "",
        "importance": memory.importance,
        "confidence": round(confidence, 2),
        "access_count": access_count,
        "accessCount": access_count,
        "last_accessed_at": last_accessed_at.isoformat(sep=" ") if last_accessed_at else "",
        "lastAccessedAt": last_accessed_at.isoformat(sep=" ") if last_accessed_at else "",
        "retrieval_score": round(float(getattr(memory, "_retrieval_score", 0.0)), 2),
        "retrieval_reason": str(getattr(memory, "_retrieval_reason", "")),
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

# ── Time Decay (Ebbinghaus Forgetting Curve) ────────────────────


def _time_decay(memory: Memory) -> float:
    """Compute time-based retention using the Ebbinghaus forgetting curve.

    R = e^(-days / (importance × 30))

    - importance=1 (low): half-life ≈ 21 days, drops to 0.5 after 3 weeks
    - importance=3 (medium): half-life ≈ 62 days, drops to 0.5 after ~2 months
    - importance=5 (high): half-life ≈ 104 days, drops to 0.5 after ~3.5 months

    Uses last_accessed_at if available (memories that are frequently retrieved
    stay "fresh"), otherwise falls back to created_at.

    Returns a retention factor in [0.05, 1.0]. Memories never fully decay to zero
    (minimum 5% retention ensures they can still be recalled if highly relevant).
    """
    # Use last_accessed_at as the reference point — memories stay fresh
    # when they're frequently retrieved
    ref_time = getattr(memory, 'last_accessed_at', None)
    if ref_time is None:
        ref_time = getattr(memory, 'created_at', None)
    if ref_time is None:
        return 1.0

    days = max(0, (datetime.now() - ref_time).days)
    importance = max(1, min(5, getattr(memory, 'importance', 3)))

    # Strength: higher importance → slower decay
    # importance × 30 gives the characteristic time constant
    strength = importance * 30.0

    # Ebbinghaus exponential decay: R = e^(-t/S)
    retention = math.exp(-days / strength)

    # Floor at 0.05 — memories never fully vanish
    return max(0.05, retention)


def _mark_memory_accessed(memory: Memory, db: Session) -> None:
    """Update last_accessed_at timestamp when a memory is retrieved.

    This keeps frequently-used memories fresher in the decay curve.
    Called during semantic and keyword retrieval paths.
    """
    try:
        memory.last_accessed_at = datetime.now()
        memory.access_count = int(memory.access_count or 0) + 1
        db.commit()
    except Exception:
        pass  # Non-critical — if it fails, decay still works with created_at


def retrieve_relevant_memories(
    db: Session,
    *,
    user_id: int,
    message: str,
    limit: int = 5,
) -> list[Memory]:
    """Retrieve memories relevant to the user's current message.

    Strategy (layered fallback):
    1. Qdrant semantic search (if available) → fastest, most accurate.
       Re-ranked with importance × time-decay for a personalized result.
    2. Local embedding + cosine similarity (if embedding_service is available).
    3. Keyword-overlap scoring (importance × matched-token-count).
    4. Top memories by importance (last resort — no query match at all).

    Retrieved memories have their last_accessed_at updated to keep them
    fresher in the time-decay curve.

    Cached per-user for 60s (Redis) to speed up rapid back-and-forth turns.
    """

    # ── Cache check ─────────────────────────────────────────────
    query_key = _memory_query_key(message)
    cached = cache_service.get_memories(user_id, query_key)
    if cached is not None:
        memories = []
        for item in cached:
            mem = db.get(Memory, item.get("id"))
            if mem and not mem.is_deleted:
                mem._retrieval_score = float(item.get("retrieval_score", 0.0))
                mem._retrieval_reason = str(item.get("retrieval_reason", ""))
                _mark_memory_accessed(mem, db)
                memories.append(mem)
        if memories:
            return memories
    # ── Layer 1: Qdrant semantic search ─────────────────────────
    if vector_store.available and embedding_service.available:
        query_vec = embedding_service.encode(message)
        if query_vec is not None:
            result = _qdrant_retrieval(db, user_id, query_vec, message, limit)
            if result:
                return _finalize_retrieval(db, user_id, message, result, limit)

    # ── Fallback: load all memories for local search ─────────────
    all_memories = list_memories(db, user_id=user_id, limit=200)
    if not all_memories:
        return []

    # ── Layer 2: Local semantic path ────────────────────────────
    if embedding_service.available:
        query_vec = embedding_service.encode(message)
        if query_vec is not None:
            result = _semantic_retrieval(all_memories, query_vec, message, limit)
            return _finalize_retrieval(db, user_id, message, result, limit)

    # ── Layer 3: Keyword fallback ───────────────────────────────
    result = _keyword_retrieval(all_memories, message, limit)
    return _finalize_retrieval(db, user_id, message, result, limit)


def _finalize_retrieval(
    db: Session,
    user_id: int,
    message: str,
    memories: list[Memory],
    limit: int,
) -> list[Memory]:
    result = _filter_conflicting_memories(memories)[:limit]
    for memory in result:
        _mark_memory_accessed(memory, db)
    _cache_memories(user_id, message, result)
    return result


def _qdrant_retrieval(
    db: Session,
    user_id: int,
    query_vec: list[float],
    message: str,
    limit: int,
) -> list[Memory]:
    """Semantic retrieval via Qdrant with re-ranking.

    Steps:
    1. Search Qdrant for top candidates (2× limit for re-ranking headroom).
    2. Fetch corresponding Memory objects from MySQL.
    3. Re-rank: Qdrant similarity × importance × time-decay.
    4. Return top-N.
    """
    # Fetch more candidates than needed — re-ranking selects the best
    candidates = vector_store.search(query_vec, user_id, limit=limit * 3)
    if not candidates:
        return []

    # Batch-fetch Memory objects by ID
    memory_ids = [c["id"] for c in candidates]
    memories = _fetch_memories_by_ids(db, memory_ids)
    mem_by_id = {m.id: m for m in memories}

    # Re-rank: combine Qdrant score with importance and time decay
    scored: list[tuple[float, Memory]] = []
    for c in candidates:
        mem = mem_by_id.get(c["id"])
        if mem is None:
            continue
        # Qdrant score is cosine similarity (0-1), already converted
        qdrant_score = float(c["score"])
        if qdrant_score < SEMANTIC_RELEVANCE_THRESHOLD:
            continue
        final_score = qdrant_score * (mem.importance / 5.0) * _time_decay(mem)
        mem._retrieval_score = qdrant_score
        mem._retrieval_reason = "与本轮表达语义相关"
        scored.append((final_score, mem))

    scored.sort(key=lambda x: x[0], reverse=True)
    if scored:
        return [m for _, m in scored[:limit]]

    # All Qdrant results failed to match DB records —
    # fall back to keyword on the memories we could fetch
    return _keyword_retrieval(memories, message, limit)


def _fetch_memories_by_ids(db: Session, memory_ids: list[int]) -> list[Memory]:
    """Fetch Memory objects by their database IDs."""
    if not memory_ids:
        return []
    stmt = select(Memory).where(
        Memory.id.in_(memory_ids),
        Memory.is_deleted.is_(False),
    )
    return list(db.scalars(stmt))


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
            if sim < SEMANTIC_RELEVANCE_THRESHOLD:
                continue
            # Weight: similarity × importance × time_decay
            score = sim * (mem.importance / 5.0) * _time_decay(mem)
            mem._retrieval_score = sim
            mem._retrieval_reason = "与本轮表达语义相关"
            scored.append((score, mem))
        elif keywords:
            # Fallback for old memories without embedding
            content_lower = mem.content.lower()
            match_count = sum(1 for kw in keywords if kw.lower() in content_lower)
            if match_count > 0:
                coverage = match_count / max(1, len(keywords))
                mem._retrieval_score = min(1.0, 0.5 + coverage * 0.5)
                matched = [kw for kw in keywords if kw.lower() in content_lower][:3]
                mem._retrieval_reason = f"与本轮提到的“{'、'.join(matched)}”相关"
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
        return []

    scored: list[tuple[float, Memory]] = []
    for mem in memories:
        content_lower = mem.content.lower()
        match_count = sum(1 for kw in keywords if kw.lower() in content_lower)
        if match_count > 0:
            coverage = match_count / max(1, len(keywords))
            mem._retrieval_score = min(1.0, 0.5 + coverage * 0.5)
            matched = [kw for kw in keywords if kw.lower() in content_lower][:3]
            mem._retrieval_reason = f"与本轮提到的“{'、'.join(matched)}”相关"
            scored.append((match_count * mem.importance * _time_decay(mem), mem))

    scored.sort(key=lambda x: x[0], reverse=True)

    if scored:
        return [m for _, m in scored[:limit]]

    return []


def _memory_polarity(content: str) -> int:
    if any(marker in content for marker in ("不再", "不喜欢", "讨厌", "不想", "停止", "已经不")):
        return -1
    if any(marker in content for marker in ("喜欢", "偏好", "习惯", "希望")):
        return 1
    return 0


def _normalized_memory_subject(content: str) -> str:
    normalized = re.sub(
        r"用户|之前|现在|已经|不再|不喜欢|喜欢|讨厌|偏好|习惯|希望|停止|不想|[\s，。！？、,.!?]",
        "",
        content,
    )
    return normalized.lower()


def _memories_conflict(left: Memory, right: Memory) -> bool:
    if left.type != right.type:
        return False
    left_polarity = _memory_polarity(left.content)
    right_polarity = _memory_polarity(right.content)
    if not left_polarity or not right_polarity or left_polarity == right_polarity:
        return False
    similarity = SequenceMatcher(
        None,
        _normalized_memory_subject(left.content),
        _normalized_memory_subject(right.content),
    ).ratio()
    return similarity >= 0.6


def _filter_conflicting_memories(memories: list[Memory]) -> list[Memory]:
    """Keep only the newest memory when retrieved candidates contradict each other."""
    selected: list[Memory] = []
    for memory in memories:
        conflict_index = next(
            (index for index, existing in enumerate(selected) if _memories_conflict(existing, memory)),
            None,
        )
        if conflict_index is None:
            selected.append(memory)
            continue
        existing = selected[conflict_index]
        existing_updated = existing.updated_at or existing.created_at or datetime.min
        memory_updated = memory.updated_at or memory.created_at or datetime.min
        if memory_updated > existing_updated:
            selected[conflict_index] = memory
    return selected


# ── Embedding Generation ────────────────────────────────────────

def _generate_embedding(memory: Memory, db: Session) -> None:
    """Generate and persist embedding for a single memory.

    Called after memory creation/update. Stores embedding as JSON in MySQL
    AND upserts the vector to Qdrant for fast semantic search.

    Failures are silent — retrieval falls back gracefully.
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

    # Also upsert to Qdrant for fast vector search
    _sync_to_qdrant(memory, vec)


def _sync_to_qdrant(memory: Memory, vector: list[float] | None = None) -> None:
    """Upsert a memory to Qdrant, (re-)generating embedding if needed."""
    if not vector_store.available:
        return
    if vector is None:
        if not embedding_service.available:
            return
        vector = embedding_service.encode(memory.content)
        if vector is None:
            return
    vector_store.upsert(
        point_id=memory.id,
        vector=vector,
        payload={
            "user_id": memory.user_id,
            "type": memory.type,
            "importance": memory.importance,
        },
    )


def _delete_from_qdrant(memory_id: int) -> None:
    """Remove a memory from the Qdrant index (e.g. on soft-delete)."""
    if not vector_store.available:
        return
    vector_store.delete(memory_id)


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
            # Mark as re-accessed since the memory was relevant again
            existing.last_accessed_at = datetime.now()
            db.commit()
            continue

        memory = Memory(
            user_id=user_id,
            type=mem_type,
            content=content,
            importance=importance,
            source_conversation_id=source_conversation_id,
            last_accessed_at=datetime.now(),
        )
        db.add(memory)
        saved.append(memory)

    if saved:
        db.commit()
        for m in saved:
            db.refresh(m)
            _generate_embedding(m, db)
        logger.info("Saved %d new memories for user %d", len(saved), user_id)
        # Invalidate cache so next retrieval picks up new memories
        cache_service.invalidate_user(user_id)

    return saved


# ── Memory Summarization & Merging ────────────────────────────────

MEMORY_MERGE_PROMPT = """将以下关于同一主题的记忆碎片合并为一条完整、自然的记忆描述。

要求：
- 保留最重要的细节，删除重复内容
- 用 1-2 句话表达，使用自然中文
- 如果记忆之间有矛盾，保留最新的信息
- importance 取原始记忆中的最高值加 1（上限 5）

原始记忆（每条一行）：
{memories}

输出 JSON：
{{"content": "合并后的记忆", "type": "原始类型", "importance": 1-5}}"""


def find_similar_memory_clusters(
    db: Session,
    user_id: int,
    similarity_threshold: float = 0.85,
    max_memories: int = 200,
) -> list[list[Memory]]:
    """Find clusters of highly similar memories for potential merging.

    Uses Qdrant (when available) or embedding cosine similarity to find pairs
    above the similarity threshold, then groups them into clusters.

    Returns a list of clusters, each containing 2+ related Memory objects.
    """
    memories = list_memories(db, user_id=user_id, limit=max_memories)
    if len(memories) < 2:
        return []

    # Only consider memories with embeddings
    with_emb = [m for m in memories if m.embedding]
    if len(with_emb) < 2:
        return []

    # Build similarity pairs
    import json

    pairs: list[tuple[float, Memory, Memory]] = []
    for i in range(len(with_emb)):
        for j in range(i + 1, len(with_emb)):
            m_a, m_b = with_emb[i], with_emb[j]
            sim = embedding_service.cosine_similarity(m_a.embedding, m_b.embedding)
            if sim >= similarity_threshold:
                pairs.append((sim, m_a, m_b))

    if not pairs:
        return []

    # Union-Find to cluster memories
    parent: dict[int, int] = {m.id: m.id for m in with_emb}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: int, y: int) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry

    for _, m_a, m_b in pairs:
        union(m_a.id, m_b.id)

    # Collect clusters
    clusters_map: dict[int, list[Memory]] = {}
    for m in with_emb:
        root = find(m.id)
        clusters_map.setdefault(root, []).append(m)

    # Return clusters with 2+ members, sorted by size desc
    clusters = [c for c in clusters_map.values() if len(c) >= 2]
    clusters.sort(key=len, reverse=True)

    logger.info(
        "Found %d memory clusters for user %d (from %d pairs)",
        len(clusters),
        user_id,
        len(pairs),
    )
    return clusters


def merge_memory_cluster(
    db: Session,
    memories: list[Memory],
    user_id: int,
) -> Memory | None:
    """Use LLM to merge a cluster of similar memories into one.

    Marks the original memories as deleted (is_deleted=True) with a note
    pointing to the new merged memory.

    Returns the new Memory object, or None if merging failed.
    """
    if len(memories) < 2 or not llm_client.available:
        return None

    # Build prompt with memory contents
    mem_lines = "\n".join(
        f"- [{m.type}] importance={m.importance}: {m.content}" for m in memories
    )
    prompt = MEMORY_MERGE_PROMPT.format(memories=mem_lines)

    try:
        result = llm_client.json_chat(
            [{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=256,
        )
    except Exception as exc:
        logger.error("Memory merge LLM call failed: %s", exc)
        return None

    merged_content = str(result.get("content", "")).strip()
    merged_type = str(result.get("type", memories[0].type)).strip()
    merged_importance = min(5, max(1, int(result.get("importance", 3))))

    if not merged_content or len(merged_content) < 4:
        logger.warning("Memory merge returned empty or too-short content")
        return None

    # Create the merged memory
    merged = Memory(
        user_id=user_id,
        type=merged_type if merged_type in MEMORY_META else memories[0].type,
        content=merged_content,
        importance=merged_importance,
        note=f"合并自 {len(memories)} 条相关记忆 (IDs: {', '.join(str(m.id) for m in memories)})",
        last_accessed_at=datetime.now(),
    )
    db.add(merged)
    db.commit()
    db.refresh(merged)

    # Generate embedding for the new memory
    _generate_embedding(merged, db)

    # Mark original memories as deleted
    for m in memories:
        m.is_deleted = True
        m.note = f"{m.note or ''} [Merged → memory #{merged.id}]".strip()
    db.commit()

    logger.info(
        "Merged %d memories → #%d (type=%s, importance=%d) for user %d",
        len(memories),
        merged.id,
        merged.type,
        merged.importance,
        user_id,
    )
    return merged


def auto_merge_for_user(
    db: Session,
    user_id: int,
    max_clusters: int = 3,
) -> list[Memory]:
    """Find and merge similar memory clusters for a user.

    Called after chat turns to keep the memory base clean.
    Merges at most `max_clusters` clusters per invocation.

    Returns list of newly created merged Memory objects.
    """
    clusters = find_similar_memory_clusters(db, user_id=user_id)
    merged: list[Memory] = []

    for cluster in clusters[:max_clusters]:
        result = merge_memory_cluster(db, cluster, user_id)
        if result:
            merged.append(result)

    return merged
