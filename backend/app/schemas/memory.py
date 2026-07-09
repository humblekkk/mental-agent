from pydantic import BaseModel, Field


class MemoryCreate(BaseModel):
    user_id: int = 1
    type: str = Field(min_length=1, max_length=32)
    content: str = Field(min_length=1, max_length=512)
    note: str | None = Field(default=None, max_length=1024)
    importance: int = Field(default=3, ge=1, le=5)


class MemoryUpdate(BaseModel):
    type: str | None = Field(default=None, min_length=1, max_length=32)
    content: str | None = Field(default=None, min_length=1, max_length=512)
    note: str | None = Field(default=None, max_length=1024)
    importance: int | None = Field(default=None, ge=1, le=5)
