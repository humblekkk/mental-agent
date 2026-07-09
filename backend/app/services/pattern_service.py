"""Pattern service — read / refresh emotion patterns via DB + LLM."""

import json
import logging
from datetime import datetime, timedelta

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.emotion_pattern import EmotionPattern
from app.services.llm_service import llm_client
from app.services.prompts import PATTERN_ANALYSIS_PROMPT

logger = logging.getLogger(__name__)

# ── Pattern type → display title ────────────────────────────────

_PATTERN_TITLES: dict[str, str] = {
    "pressure_source": "长期压力来源",
    "pattern_summary": "情绪模式摘要",
    "positive_change": "正向变化",
}


def _confidence_to_level(pattern_type: str, confidence: float) -> str:
    if pattern_type == "positive_change":
        return "positive"
    if confidence >= 0.7:
        return "high"
    if confidence >= 0.4:
        return "medium"
    return "low"


# ── Public API ──────────────────────────────────────────────────

def _llm_analyze_patterns(conversation_text: str) -> list[dict]:
    """Call LLM to analyze patterns from conversation text.

    Uses chat() (not json_chat) because DeepSeek may produce malformed
    JSON even with response_format=json_object.  Includes robust fallback
    parsing similar to memory_service.
    """
    try:
        response = llm_client.chat(
            [{"role": "user", "content": PATTERN_ANALYSIS_PROMPT.format(conversations=conversation_text)}],
            temperature=0.3,
            max_tokens=1024,
        )
    except Exception as exc:
        logger.error("LLM pattern analysis call failed: %s", exc)
        return []

    return _parse_pattern_json(response)


def _parse_pattern_json(raw: str) -> list[dict]:
    """Robust JSON parser for LLM pattern analysis output.

    Handles:
    - Pure JSON object: {"patterns": [...]}
    - Naked array: [...]
    - Markdown-fenced JSON
    """
    import re

    cleaned = re.sub(r'^```(?:json)?\s*\n?', '', raw.strip())
    cleaned = re.sub(r'\n?```\s*$', '', cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to extract JSON object from text
        match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if not match:
            logger.warning("No JSON object found in pattern analysis response")
            return []
        try:
            result = json.loads(match.group())
        except json.JSONDecodeError as exc:
            logger.warning("Failed to parse pattern JSON: %s", exc)
            return []

    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        return result.get("patterns", [])

    return []


def get_patterns(db: Session, *, user_id: int) -> dict:
    """Return existing patterns for a user from the DB."""

    rows = list(
        db.scalars(
            select(EmotionPattern)
            .where(EmotionPattern.user_id == user_id)
            .order_by(desc(EmotionPattern.confidence))
        )
    )

    items = []
    summaries: list[str] = []
    positive_changes: list[str] = []

    for row in rows:
        desc_text = row.description or ""
        items.append({
            "id": row.id,
            "title": _PATTERN_TITLES.get(row.pattern_type, row.pattern_type),
            "summary": desc_text,
            "level": _confidence_to_level(row.pattern_type, row.confidence or 0),
        })
        if row.pattern_type == "pattern_summary":
            summaries.append(desc_text)
        elif row.pattern_type == "positive_change":
            positive_changes.append(desc_text)

    return {
        "items": items,
        "summaries": summaries,
        "positive_changes": positive_changes,
        "refreshed": False,
    }


def refresh_patterns(db: Session, *, user_id: int) -> dict:
    """Run LLM analysis on recent conversations and upsert patterns."""

    # ── Fetch recent user messages ──
    thirty_days_ago = datetime.now() - timedelta(days=30)

    conversations = list(
        db.scalars(
            select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.role == "user",
                Conversation.created_at >= thirty_days_ago,
            )
            .order_by(desc(Conversation.created_at))
            .limit(50)
        )
    )

    if not conversations:
        logger.info("No recent conversations for user %d — returning existing patterns", user_id)
        result = get_patterns(db, user_id=user_id)
        result["refreshed"] = False
        return result

    # ── Build conversation text for prompt ──
    conversation_lines: list[str] = []
    for c in reversed(conversations):  # chronological order
        date_str = c.created_at.strftime("%m-%d") if c.created_at else "??-??"
        conversation_lines.append(f"[{date_str}] {c.content}")

    conversation_text = "\n".join(conversation_lines)

    # ── LLM analysis ──
    if not llm_client.available:
        logger.warning("LLM unavailable — returning existing patterns without refresh")
        result = get_patterns(db, user_id=user_id)
        result["refreshed"] = False
        return result

    patterns_raw = _llm_analyze_patterns(conversation_text)

    if not patterns_raw:
        logger.info("LLM returned no patterns for user %d", user_id)
        result = get_patterns(db, user_id=user_id)
        result["refreshed"] = True
        return result

    # ── Upsert: delete old patterns for this user, insert new ones ──
    db.query(EmotionPattern).filter(
        EmotionPattern.user_id == user_id,
    ).delete()

    today = datetime.now().date()
    for p in patterns_raw:
        pattern_type = str(p.get("type", "")).strip()
        description = str(p.get("description", "")).strip()
        confidence = float(p.get("confidence", 0.5))

        if not pattern_type or not description:
            continue

        db.add(EmotionPattern(
            user_id=user_id,
            pattern_type=pattern_type,
            description=description,
            confidence=confidence,
            sample_count=len(conversations),
            start_date=conversations[-1].created_at.date() if conversations[-1].created_at else today,
            end_date=conversations[0].created_at.date() if conversations[0].created_at else today,
        ))

    db.commit()
    logger.info("Refreshed %d patterns for user %d", len(patterns_raw), user_id)

    result = get_patterns(db, user_id=user_id)
    result["refreshed"] = True
    return result
