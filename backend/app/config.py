from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
DEPRECATED_MODEL_MAP = {
    "gemini-2.5-flash": "gemini-3.5-flash-lite",
    "llama-3.3-70b-versatile": "qwen/qwen3.8-27b",
}


class Settings(BaseSettings):
    """Application settings loaded from backend/.env and environment variables."""

    gemini_api_key: str = ""
    gemini_backup_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # Optional OpenAI-compatible fallback (Groq, xAI Grok, Ollama, OpenRouter, OpenAI)
    fallback_api_key: str = ""
    fallback_base_url: str = "https://api.groq.com/openai/v1"
    fallback_model: str = "qwen/qwen3.8-27b"

    app_name: str = "The Conversational Times API"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_gemini_configured(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key) and key != "your_gemini_api_key_here"

    @property
    def is_backup_gemini_configured(self) -> bool:
        key = self.gemini_backup_api_key.strip()
        return bool(key) and key != "your_gemini_api_key_here"

    @property
    def is_fallback_configured(self) -> bool:
        key = self.fallback_api_key.strip()
        url = self.fallback_base_url.strip().lower()
        is_local = "localhost" in url or "127.0.0.1" in url
        return (bool(key) and not key.startswith("your_")) or (is_local and bool(self.fallback_model.strip()))

    @property
    def effective_gemini_model(self) -> str:
        return DEPRECATED_MODEL_MAP.get(self.gemini_model, self.gemini_model)

    @property
    def effective_fallback_model(self) -> str:
        return DEPRECATED_MODEL_MAP.get(self.fallback_model, self.fallback_model)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
