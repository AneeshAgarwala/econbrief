"""Application settings, loaded from environment variables and the repository's `.env` file."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]

# Chosen on 25 December 2026 for its cost, among the models that passed (docs/Tech_stack.md §5).
DEFAULT_LLM_MODEL = "openai/gpt-6.2-sol"


class Settings(BaseSettings):
    """Typed configuration. Add new keys here and to `.env.example`."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EconBrief API"
    environment: str = "local"
    log_level: str = "INFO"
    database_url: str = f"sqlite:///{(REPO_ROOT / 'data' / 'econbrief.db').as_posix()}"
    # Browser origins allowed to call the API (the Next.js dev server).
    cors_origins: list[str] = ["http://localhost:3000"]
    openrouter_api_key: SecretStr | None = None
    llm_model: str = DEFAULT_LLM_MODEL

    @field_validator("llm_model")
    @classmethod
    def _blank_means_default(cls, value: str) -> str:
        """`LLM_MODEL=` in .env, as in .env.example, leaves the default in place."""
        return value.strip() or DEFAULT_LLM_MODEL


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings instance."""
    return Settings()
