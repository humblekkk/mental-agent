"""Growth schemas — aligned with frontend src/types/pattern.ts."""

from pydantic import BaseModel, Field


class GrowthStatItem(BaseModel):
    title: str
    value: str
    caption: str
    tone: str  # purple | blue | green | orange


class TrendPointItem(BaseModel):
    date: str
    score: float


class PressureSourceItem(BaseModel):
    name: str
    level: str
    score: float
    tone: str  # purple | blue | green | orange


class GrowthSummaryData(BaseModel):
    stats: list[GrowthStatItem] = Field(default_factory=list)
    trend: list[TrendPointItem] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    pressure_sources: list[PressureSourceItem] = Field(default_factory=list)
    positive_changes: list[str] = Field(default_factory=list)


class EmotionTrendData(BaseModel):
    items: list[TrendPointItem] = Field(default_factory=list)
