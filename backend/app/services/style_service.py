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

    style = StyleLog(user_id=user_id, phrase=phrase, category=category)
    db.add(style)
    db.commit()
    db.refresh(style)
    return style


# ── Retrieval ───────────────────────────────────────────────────

def get_user_styles(db: Session, *, user_id: int, limit: int = 3) -> list[str]:
    """Return the user's top style phrases for prompt injection.

    Returns list of style phrase strings, ordered by count descending.
    """
    styles = db.scalars(
        select(StyleLog)
        .where(StyleLog.user_id == user_id)
        .order_by(desc(StyleLog.count), desc(StyleLog.created_at))
        .limit(limit)
    ).all()
    return [s.phrase for s in styles]
