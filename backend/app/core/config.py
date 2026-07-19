from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "mysql+pymysql://root:password@localhost:3306/emotion_companion?charset=utf8mb4"
    app_env: str = "development"
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Comma-separated CORS origins.",
    )
    jwt_secret_key: str = Field(
        default="emotion-companion-dev-secret-change-in-production",
        description="JWT signing secret key.",
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis URL for caching")
    redis_enabled: bool = Field(default=True, description="Enable Redis caching")

    # Qdrant
    qdrant_url: str = Field(default="http://localhost:6333", description="Qdrant server URL")
    qdrant_api_key: str = Field(default="", description="Qdrant API key (optional)")
    qdrant_collection: str = Field(default="memories", description="Qdrant collection name")

    # LLM
    llm_provider: str = Field(default="deepseek", description="LLM provider: deepseek, qwen, openai")
    llm_api_key: str = Field(default="", description="API key for LLM provider")
    llm_base_url: str = Field(default="https://api.deepseek.com/v1", description="LLM API base URL")
    llm_model: str = Field(default="deepseek-chat", description="LLM model name")
    llm_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
