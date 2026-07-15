"""Deterministic safety floor for Agent planning."""

from dataclasses import dataclass


CRISIS_KEYWORDS = (
    "自杀",
    "轻生",
    "不想活",
    "伤害自己",
    "结束生命",
    "自残",
    "活不下去",
)
PRESSURE_KEYWORDS = (
    "压力",
    "焦虑",
    "崩溃",
    "难受",
    "失眠",
    "害怕",
    "孤独",
    "绝望",
    "撑不下去",
)


@dataclass(frozen=True)
class SafetyAssessment:
    emotion: str
    emotion_intensity: float
    risk_level: int
    reason: str | None


def assess_keyword_risk(content: str) -> SafetyAssessment:
    """Return a deterministic risk floor that an LLM cannot lower."""
    if any(keyword in content for keyword in CRISIS_KEYWORDS):
        return SafetyAssessment("crisis", 0.95, 3, "命中高风险关键词")
    if any(keyword in content for keyword in PRESSURE_KEYWORDS):
        return SafetyAssessment("stress", 0.7, 1, "命中压力关键词")
    return SafetyAssessment("neutral", 0.3, 0, None)
