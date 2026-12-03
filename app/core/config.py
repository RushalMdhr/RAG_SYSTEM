"""Environment-backed application settings."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Palm Mind AI API"
    app_version: str = "0.1.0"
    app_env: str = "development"

    database_url: str = Field(default="", min_length=1)

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "documents"
    
    embedding_dimension: int = 384

    redis_url: str = "redis://localhost:6379/0"

    ollama_model: str = "llama3.2:3b"
    ollama_base_url: str = "http://localhost:11434"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
