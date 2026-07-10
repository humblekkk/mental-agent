from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)
    nickname: str | None = Field(default=None, max_length=64)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: int
    user_id: int
    username: str
    nickname: str | None = None
    avatar_url: str | None = None


class TokenResponse(BaseModel):
    id: int
    user_id: int
    username: str
    nickname: str | None = None
    avatar_url: str | None = None
    token: str
    token_type: str = "bearer"


class ProfileUpdateRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=64)
    avatar_url: str | None = Field(default=None, max_length=512)
