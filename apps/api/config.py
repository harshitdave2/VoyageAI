"""
Application configuration via pydantic-settings.

All configuration is sourced from environment variables.
The Settings class provides typed, validated access to every config value.

Usage:
    from config import settings
    print(settings.database_url)

A module-level `settings` singleton is exported so imports are cheap.
The @lru_cache on get_settings() means env vars are read exactly once.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parent
ROOT_DIR = API_DIR.parents[1] if API_DIR.parent.name == "apps" else API_DIR


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------
    app_name: str = "Travel Planner API"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------
    api_prefix: str = "/api/v1"

    # ------------------------------------------------------------------
    # Database (PostgreSQL via asyncpg)
    # ------------------------------------------------------------------
    database_url: str
    # Connection pool sizing — keep small in dev, increase via env in prod.
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # ------------------------------------------------------------------
    # Cache (Redis)
    # ------------------------------------------------------------------
    redis_url: str

    # ------------------------------------------------------------------
    # Vector / pgvector
    # ------------------------------------------------------------------
    # Set ENABLE_VECTORS=true only on environments where the PostgreSQL
    # `vector` extension is installed (production, staging).
    # When false, embedding columns fall back to JSONB so local
    # development works on plain PostgreSQL without pgvector.
    enable_vectors: bool = False

    # ------------------------------------------------------------------
    # Security
    # ------------------------------------------------------------------
    secret_key: str

    # JWT-specific settings (separate from secret_key for least-privilege)
    jwt_secret_key: str = ""          # Falls back to secret_key if unset
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 30
    bcrypt_rounds: int = 12

    # ------------------------------------------------------------------
    # LLM / AI (Phase 6A+)
    # ------------------------------------------------------------------
    # OpenAI provider is DISABLED unless openai_api_key is set.
    # All fields default to safe, test-friendly values.
    openai_api_key: str = ""                    # OPENAI_API_KEY — leave empty to disable
    openai_model: str = "gpt-4o-mini"           # Default chat model
    openai_timeout_seconds: float = 30.0        # Per-request timeout (seconds)
    openai_max_retries: int = 3                 # Retry count on transient errors
    llm_temperature: float = 0.7                # Sampling temperature [0.0, 2.0]
    llm_max_tokens: int = 4096                  # Max completion tokens
    prompt_templates_dir: str = ""              # Override prompt template directory
                                                 # (empty = use package default)

    # Stored as a comma-separated string in the environment so it works
    # cleanly with Docker Compose and shell environments.
    # Example: CORS_ORIGINS=http://localhost:3000,https://app.example.com
    cors_origins_raw: str = Field(default="http://localhost:3000", validation_alias=AliasChoices("cors_origins_raw", "CORS_ORIGINS"))

    @field_validator("secret_key")
    @classmethod
    def secret_key_must_be_strong(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        return v

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS_ORIGINS into a list."""
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @property
    def effective_jwt_key(self) -> str:
        """Use dedicated JWT key if set; fall back to secret_key."""
        return self.jwt_secret_key if self.jwt_secret_key else self.secret_key

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings singleton."""
    return Settings()


# Convenience singleton — import this directly throughout the codebase.
settings: Settings = get_settings()
