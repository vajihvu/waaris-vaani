"""
Application settings loaded from environment variables.
Every API key is optional — the app starts and runs with no .env file.
Missing keys disable features and show a 'key not set' message in the UI.
"""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App basics
    app_env: str = "development"
    port: int = 3000
    database_url: str = "sqlite:////app/data/waaris.db"
    retention_hours: int = 24

    # LLM extraction (optional)
    llm_provider: Literal["none", "anthropic", "openai"] = "none"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    llm_model: str = "claude-haiku-4-5"
    llm_timeout_s: int = 15

    # Server speech-to-text (optional)
    stt_provider: Literal["none", "whisper", "wispr"] = "none"
    stt_api_key: str = ""

    # Privacy / rate limiting
    pseudonymise_names: bool = False
    rate_limit_per_min: int = 30
    allowed_origins: str = ""

    # ------------------------------------------------------------------ #
    # Derived feature flags (not env vars — computed from the above)       #
    # ------------------------------------------------------------------ #

    @property
    def llm_enabled(self) -> bool:
        """True only if a provider is selected AND its key is non-empty."""
        if self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key)
        if self.llm_provider == "openai":
            return bool(self.openai_api_key)
        return False

    @property
    def stt_server_enabled(self) -> bool:
        """True only if a server STT provider is selected AND its key is set."""
        return self.stt_provider != "none" and bool(self.stt_api_key)

    @property
    def demo_mode(self) -> bool:
        """True when the LLM is not available; fallback parser is active."""
        return not self.llm_enabled


# Single shared instance — imported everywhere as `from app.config import settings`
settings = Settings()
