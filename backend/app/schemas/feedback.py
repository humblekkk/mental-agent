from datetime import datetime

from typing import Literal

from pydantic import BaseModel, Field, model_validator

FeedbackReason = Literal[
    "too_preachy",
    "too_template",
    "too_many_questions",
    "missed_point",
    "memory_not_wanted",
    "too_long",
]


class FeedbackCreate(BaseModel):
    conversation_id: int
    rating: int = Field(..., ge=-1, le=1, description="+1 thumbs up, -1 thumbs down, 0 removes")
    reason: FeedbackReason | None = None

    @model_validator(mode="after")
    def validate_reason(self) -> "FeedbackCreate":
        if self.reason and self.rating != -1:
            raise ValueError("A reason can only be supplied for thumbs-down feedback")
        return self


class FeedbackResponse(BaseModel):
    id: int
    user_id: int
    conversation_id: int
    rating: int
    created_at: datetime | str


class FeedbackSummary(BaseModel):
    total: int
    thumbs_up: int
    thumbs_down: int
    recent_low_rated: list[dict]
