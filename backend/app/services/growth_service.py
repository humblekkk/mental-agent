"""Growth service — real DB queries for growth summary and emotion trends."""

import logging
from datetime import datetime, timedelta

from sqlalchemy import func, desc, text, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.emotion_pattern import EmotionPattern

logger = logging.getLogger(__name__)

# ── Tone helpers ─────────────────────────────────────────────────

_TONES = ["purple", "blue", "green", "orange"]


def _tone_for_index(idx: int) -> str:
    return _TONES[idx % len(_TONES)]


def _trend_str(current: int, previous: int) -> str:
    diff = current - previous
    if diff > 0:
        return f"+{diff}"
    if diff < 0:
        return str(diff)
    return "0"


# ── Growth Summary ──────────────────────────────────────────────

def get_growth_summary(db: Session, *, user_id: int) -> dict:
    """Build the growth summary dashboard for a user."""

    now = datetime.now()
    thirty_days_ago = now - timedelta(days=30)
    sixty_days_ago = now - timedelta(days=60)

    # ── recording days ──
    total_days = db.scalar(
        select(func.count(func.distinct(func.date(Conversation.created_at)))).where(
            Conversation.user_id == user_id
        )
    ) or 0

    recent_days = db.scalar(
        select(func.count(func.distinct(func.date(Conversation.created_at)))).where(
            Conversation.user_id == user_id,
            Conversation.created_at >= thirty_days_ago,
        )
    ) or 0

    prev_days = db.scalar(
        select(func.count(func.distinct(func.date(Conversation.created_at)))).where(
            Conversation.user_id == user_id,
            Conversation.created_at >= sixty_days_ago,
            Conversation.created_at < thirty_days_ago,
        )
    ) or 0

    # ── high-pressure conversations ──
    high_pressure = db.scalar(
        select(func.count(Conversation.id)).where(
            Conversation.user_id == user_id,
            Conversation.role == "user",
            Conversation.risk_level >= 2,
        )
    ) or 0

    high_pressure_recent = db.scalar(
        select(func.count(Conversation.id)).where(
            Conversation.user_id == user_id,
            Conversation.role == "user",
            Conversation.risk_level >= 2,
            Conversation.created_at >= thirty_days_ago,
        )
    ) or 0

    # ── positive change count ──
    positive_count = db.scalar(
        select(func.count(EmotionPattern.id)).where(
            EmotionPattern.user_id == user_id,
            EmotionPattern.pattern_type == "positive_change",
        )
    ) or 0

    positive_count_recent = db.scalar(
        select(func.count(EmotionPattern.id)).where(
            EmotionPattern.user_id == user_id,
            EmotionPattern.pattern_type == "positive_change",
            EmotionPattern.created_at >= thirty_days_ago,
        )
    ) or 0

    # ── build stats ──
    stats = [
        {
            "title": "记录天数",
            "value": str(total_days),
            "caption": f"近30天 {recent_days} 天",
            "tone": _tone_for_index(0),
        },
        {
            "title": "高压对话",
            "value": str(high_pressure),
            "caption": f"近30天 {high_pressure_recent} 次",
            "tone": _tone_for_index(1),
        },
        {
            "title": "正向变化",
            "value": str(positive_count),
            "caption": f"近30天 +{positive_count_recent}",
            "tone": _tone_for_index(2),
        },
        {
            "title": "陪伴天数",
            "value": f"{total_days} 天",
            "caption": "我们一起走过的日子",
            "tone": _tone_for_index(3),
        },
    ]

    # ── emotion trend (last 30 days) ──
    trend_rows = list(
        db.execute(
            select(
                func.date(Conversation.created_at).label("d"),
                func.avg(Conversation.emotion_score).label("avg_score"),
            )
            .where(
                Conversation.user_id == user_id,
                Conversation.role == "user",
                Conversation.created_at >= thirty_days_ago,
            )
            .group_by(text("d"))
            .order_by(text("d"))
        )
    )
    trend = [
        {"date": row.d.strftime("%m-%d") if hasattr(row.d, "strftime") else str(row.d)[-5:],
         "score": round(float(row.avg_score), 2)}
        for row in trend_rows
    ]

    # ── topics from pressure_source patterns ──
    pressure_patterns = list(
        db.scalars(
            select(EmotionPattern)
            .where(
                EmotionPattern.user_id == user_id,
                EmotionPattern.pattern_type == "pressure_source",
            )
            .order_by(desc(EmotionPattern.confidence))
        )
    )
    topics: list[str] = []
    for p in pressure_patterns:
        # Extract short topic labels from description
        desc_text = p.description or ""
        # Take first sentence or phrase as topic
        topic = desc_text.split("，")[0].split("、")[0].strip()
        if topic and topic not in topics:
            topics.append(topic)

    # ── pressure sources ──
    pressure_sources = []
    for i, p in enumerate(pressure_patterns[:6]):
        level_label = "偏高" if (p.confidence or 0) >= 0.7 else "中等" if (p.confidence or 0) >= 0.4 else "偏低"
        pressure_sources.append({
            "name": p.description or "",
            "level": level_label,
            "score": round((p.confidence or 0) * 100),
            "tone": _tone_for_index(i),
        })

    # ── positive changes ──
    positive_rows = list(
        db.scalars(
            select(EmotionPattern)
            .where(
                EmotionPattern.user_id == user_id,
                EmotionPattern.pattern_type == "positive_change",
            )
            .order_by(desc(EmotionPattern.created_at))
            .limit(5)
        )
    )
    positive_changes = [p.description for p in positive_rows if p.description]

    return {
        "stats": stats,
        "trend": trend,
        "topics": topics,
        "pressure_sources": pressure_sources,
        "positive_changes": positive_changes,
    }


# ── Emotion Trend ───────────────────────────────────────────────

def get_emotion_trend(db: Session, *, user_id: int, days: int = 30) -> dict:
    """Return daily average emotion score for the last N days."""

    since = datetime.now() - timedelta(days=days)

    rows = list(
        db.execute(
            select(
                func.date(Conversation.created_at).label("d"),
                func.avg(Conversation.emotion_score).label("avg_score"),
            )
            .where(
                Conversation.user_id == user_id,
                Conversation.role == "user",
                Conversation.created_at >= since,
            )
            .group_by(text("d"))
            .order_by(text("d"))
        )
    )

    items = [
        {"date": row.d.strftime("%m-%d") if hasattr(row.d, "strftime") else str(row.d)[-5:],
         "score": round(float(row.avg_score), 2)}
        for row in rows
    ]

    return {"items": items}
