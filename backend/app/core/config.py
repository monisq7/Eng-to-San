from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration supplied exclusively through environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite+aiosqlite:///sanskrita.db"
    cors_origins: str = "http://localhost:5173,http://localhost:8080,http://127.0.0.1:5173"
    auto_create_schema: bool = True

    translator_backend: Literal["indictrans2", "demo"] = "demo"
    indictrans2_model_id: str = "ai4bharat/indictrans2-en-indic-dist-200M"
    hf_token: str | None = Field(default=None, repr=False)
    model_device: str = "auto"
    max_new_tokens: int = Field(default=256, ge=16, le=512)

    enable_wsd: bool = True
    enable_grammar_validation: bool = True
    enable_sandhi_correction: bool = True
    enable_fuzzy_confidence: bool = True
    enable_auto_regeneration: bool = True

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
