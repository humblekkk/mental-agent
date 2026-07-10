from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: int
    message: str = Field(min_length=1, max_length=4000)
    voice_input: bool = False
    audio_data: str | None = Field(
        default=None,
        description="Base64-encoded audio bytes (optional, for multimodal emotion analysis)",
    )


class ChatHistoryQuery(BaseModel):
    user_id: int
    limit: int = Field(default=30, ge=1, le=100)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    voice: str = "zh-CN-XiaoxiaoNeural"
    rate: str = Field(
        default="+0%",
        pattern=r"^[+-]\d{1,2}%$",
        description="Speaking rate, e.g. '+10%', '-15%', '+0%'",
    )
