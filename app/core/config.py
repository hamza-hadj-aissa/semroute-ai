from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",  # or "forbid" if you want strict validation
    )

    PROJECT_NAME: str = "SemRoute-AI"
    VERSION: str = "0.1.0"

    REDIS_URL: str = "redis://localhost:6379/0"
    QDRANT_URL: str = "http://localhost:6333"

    LLM_PROVIDER: str = "groq"

    GROQ_API_KEY: str
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_DEFAULT_MODEL: str = "openai/gpt-oss-20b"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    TINY_MODEL_NAME: str = "qwen2.5:0.5b"
    SMALL_MODEL_NAME: str = "qwen2.5:3b"

    LLM_TIMEOUT: int = 30
    LLM_MAX_RETRIES: int = 3


settings = Settings()
