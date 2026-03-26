from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql+asyncpg://modelbench:modelbench@localhost:5432/modelbench"
    database_url_sync: str = "postgresql://modelbench:modelbench@localhost:5432/modelbench"

    # LLM providers
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # App
    secret_key: str = "change-me-in-production"
    backend_url: str = "http://localhost:8000"
    debug: bool = False

    # Eval defaults
    default_concurrency: int = 10
    default_model: str = "claude-sonnet-4-20250514"
    llm_judge_model: str = "claude-sonnet-4-20250514"

    # Alerts
    regression_threshold: float = 0.05


@lru_cache
def get_settings() -> Settings:
    return Settings()
