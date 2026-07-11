from datetime import datetime

from pydantic import BaseModel, Field


class FeedbackCreate(BaseModel):
    user_id: int
    conversation_id: int
    rating: int = Field(..., ge=-1, le=1, description="+1 thumbs up, -1 thumbs down")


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
