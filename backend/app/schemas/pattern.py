"""Pattern schemas — aligned with frontend expectations."""

from pydantic import BaseModel, Field


class PatternItem(BaseModel):
    id: int
    title: str
    summary: str
    level: str  # high | medium | low | positive


class PatternData(BaseModel):
    items: list[PatternItem] = Field(default_factory=list)
    summaries: list[str] = Field(default_factory=list)
    positive_changes: list[str] = Field(default_factory=list)
    refreshed: bool = False
