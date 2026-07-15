"""
Application configuration loaded from environment variables / .env file.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Azure OpenAI ───────────────────────────────────────────────────────────
    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_api_version: str = "2024-02-01"
    azure_openai_deployment: str = "gpt-4o"          # your deployment name

    # ── Optional rate / size limits ────────────────────────────────────────────
    max_file_size_kb: int = 500                        # skip files larger than this
    max_files: int = 150                               # max repo files to analyse
    request_timeout: int = 60                          # seconds for VCS API calls

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
