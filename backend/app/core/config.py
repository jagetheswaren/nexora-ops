import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NEXORA OPS"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./nexora.db"
    sqlite_fallback_url: str = "sqlite:///./nexora.db"
    ai_provider: str = "gemini"
    ai_fallback_order: str = "gemini,ollama,anthropic"
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model_fast: str = "qwen2.5:3b"
    ollama_model_strong: str = "qwen2.5:7b"
    slack_webhook_url: str = ""
    admin_password: str = ""
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_ai_provider(self) -> str:
        """Use Gemini when GEMINI_API_KEY is non-empty; otherwise fall back to local Ollama."""
        return "gemini" if self.gemini_api_key.strip() else "ollama"

    @property
    def fallback_provider_list(self) -> list[str]:
        items = [p.strip().lower() for p in self.ai_fallback_order.split(",") if p.strip()]
        primary = self.effective_ai_provider
        ordered = [primary]
        if primary == "gemini" and "ollama" not in ordered:
            ordered.append("ollama")
        for p in items:
            if p not in ordered:
                ordered.append(p)
        return ordered


@lru_cache
def get_settings() -> Settings:
    return Settings()


def configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
