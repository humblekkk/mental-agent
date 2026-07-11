"""Style service — record and retrieve user-preferred reply styles.

Prevents reply templatization by:
1. Extracting style patterns from assistant replies via LLM
2. Injecting top user style preferences into the system prompt
"""

import json
import logging
import re
from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.style_log import StyleLog
from app.services.cache_service import cache_service
from app.services.llm_service import llm_client
from app.services.prompts import STYLE_EXTRACTION_PROMPT

logger = logging.getLogger(__name__)

# ── Max style patterns per user ──
MAX_STYLES_PER_USER = 8


# ── Extraction ──────────────────────────────────────────────────

def extract_styles_from_reply(reply: str) -> list[dict[str, str]]:
    """Use LLM to extract style characteristics from an assistant reply.

    Returns list of {{category, phrase}} dicts. Empty list on failure.
    """
    if not llm_client.available or len(reply) < 20:
        return []

    try:
        prompt = STYLE_EXTRACTION_PROMPT.format(reply=reply)
        response = llm_client.chat(
            [{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=256,
        )
        return _parse_style_json(response)
    except Exception as exc:
        logger.warning("Style extraction failed: %s", exc)
        return []


def _parse_style_json(raw: str) -> list[dict[str, str]]:
    """Parse LLM style extraction output."""
    cleaned = re.sub(r'^```(?:json)?\s*\n?', '', raw.strip())
    cleaned = re.sub(r'\n?```\s*$', '', cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r'\[.*\]', cleaned, re.DOTALL)
        if not match:
            return []
        try:
            result = json.loads(match.group())
        except json.JSONDecodeError:
            return []

    if not isinstance(result, list):
        return []

    validated: list[dict[str, str]] = []
    for item in result:
        if not isinstance(item, dict):
            continue
        category = str(item.get("category", "approach")).strip()
        phrase = str(item.get("phrase", "")).strip()
        if phrase and len(phrase) >= 4:
            validated.append({"category": category, "phrase": phrase})

    return validated[:3]


# ── Persistence ─────────────────────────────────────────────────

def upsert_style(db: Session, *, user_id: int, phrase: str, category: str) -> StyleLog | None:
    """Insert a new style pattern or increment count if exists."""
    if not phrase.strip():
        return None

    existing = db.scalar(
        select(StyleLog).where(
            StyleLog.user_id == user_id,
            StyleLog.phrase == phrase,
        )
    )

    if existing is not None:
        existing.count += 1  # type: ignore[operator]
        existing.created_at = datetime.now()
        db.commit()
        cache_service.invalidate_user(user_id)
        return existing

    # Prune old styles if over limit
    total = db.scalar(
        select(StyleLog).where(StyleLog.user_id == user_id)
    )
    count = db.query(StyleLog).where(StyleLog.user_id == user_id).count()
    if count >= MAX_STYLES_PER_USER:
        # Remove the least-used style
        oldest = db.scalars(
            select(StyleLog)
            .where(StyleLog.user_id == user_id)
            .order_by(StyleLog.count, StyleLog.created_at)
            .limit(1)
        ).first()
        if oldest:
            db.delete(oldest)
            db.commit()
            cache_service.invalidate_user(user_id)

    style = StyleLog(user_id=user_id, phrase=phrase, category=category)
    db.add(style)
    db.commit()
    db.refresh(style)
    cache_service.invalidate_user(user_id)
    return style


# ── Retrieval ───────────────────────────────────────────────────

def get_user_styles(db: Session, *, user_id: int, limit: int = 3) -> list[str]:
    """Return the user's top style phrases for prompt injection.

    Returns list of style phrase strings, ordered by count descending.
    Cached for 10 minutes via Redis.
    """
    cached = cache_service.get_styles(user_id)
    if cached is not None:
        return [s for s in cached[:limit] if isinstance(s, str)]

    styles = db.scalars(
        select(StyleLog)
        .where(StyleLog.user_id == user_id)
        .order_by(desc(StyleLog.count), desc(StyleLog.created_at))
        .limit(limit)
    ).all()
    result = [s.phrase for s in styles]
    cache_service.set_styles(user_id, result)
    return result


def get_user_styles_detailed(
    db: Session, *, user_id: int, limit: int = 5
) -> list[dict[str, object]]:
    """Return the user's top style patterns with full detail for UI display.

    Returns list of dicts with category, phrase, count, and created_at.
    """
    styles = db.scalars(
        select(StyleLog)
        .where(StyleLog.user_id == user_id)
        .order_by(desc(StyleLog.count), desc(StyleLog.created_at))
        .limit(limit)
    ).all()

    if not styles:
        return []

    max_count = max(s.count for s in styles) if styles else 1

    return [
        {
            "id": s.id,
            "category": s.category or "approach",
            "phrase": s.phrase,
            "count": s.count,
            "strength": round(s.count / max(max_count, 1), 2),
            "created_at": s.created_at.isoformat() if s.created_at else "",
        }
        for s in styles
    ]


def build_style_context(style_hints: list[str]) -> str:
    """Build a natural-language style context from style hints for prompt injection.

    Instead of a flat list, produces a warm, instructional paragraph that
    guides the LLM on how to adapt its reply style.
    """
    if not style_hints:
        return ""

    hints_text = "；".join(style_hints)

    return (
        "【风格提示】用户对你之前的回复风格表现出偏好。请在本次回复中自然地融入以下风格特征，"
        "但不要刻意模仿或生硬套用——保持你本来的温暖语调，只是在这些方向上稍微靠近一些："
        f"{hints_text}"
    )
