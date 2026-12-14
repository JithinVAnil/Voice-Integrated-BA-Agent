"""Environment-driven configuration management with secure defaults."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "Voice-Integrated Business Analyst Agent API"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/ba_agent_db",
        description="PostgreSQL connection string",
    )
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10

    # Security
    SECRET_KEY: str = Field(
        default="insecure-dev-only-change-in-production",
        description="Signing key for backend tokens; must be overridden in production.",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # Microsoft Foundry (backend-only)
    AZURE_FOUNDRY_PROJECT_ENDPOINT: str = ""
    AZURE_FOUNDRY_AGENT_ID: str = ""
    AZURE_FOUNDRY_DEPLOYMENT_NAME: str = ""
    AZURE_FOUNDRY_EMBEDDING_DEPLOYMENT: str = ""
    AZURE_FOUNDRY_TIMEOUT_SECONDS: float = 30.0
    AZURE_FOUNDRY_MAX_RETRIES: int = 3

    @property
    def cors_origins(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
