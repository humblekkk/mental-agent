from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: int
    message: str = Field(min_length=1, max_length=4000)
    voice_input: bool = False


class ChatHistoryQuery(BaseModel):
    user_id: int
    limit: int = Field(default=30, ge=1, le=100)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    voice: str = "zh-CN-XiaoxiaoNeural"
