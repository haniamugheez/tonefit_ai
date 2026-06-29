"""Centralized application configuration.

Loads every environment variable in one place via pydantic-settings and exposes
a single ``settings`` instance imported across the app. This replaces the
scattered ``os.getenv`` calls in database, auth, CORS and S3 setup. Variable
names are unchanged, so runtime behaviour is identical.
"""

from typing import Optional
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed view of the app's environment configuration."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database (full URL wins; otherwise assembled from components) ---
    DATABASE_URL: Optional[str] = None
    DB_USER: Optional[str] = None
    DB_PASSWORD: Optional[str] = None
    DB_HOST: Optional[str] = None
    DB_PORT: str = "3306"
    DB_NAME: Optional[str] = None

    # --- Authentication ---
    JWT_SECRET: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 90

    # --- AWS S3 ---
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "eu-north-1"

    # --- App / CORS ---
    ALLOWED_ORIGINS: str = "http://localhost,http://localhost:3000,http://127.0.0.1"
    DEBUG: bool = False

    @property
    def database_url(self) -> str:
        """Build the SQLAlchemy URL from a full URL or individual components."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"mysql+pymysql://{self.DB_USER}:{quote_plus(self.DB_PASSWORD or '')}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def allowed_origins(self) -> list:
        """Parse the comma-separated ALLOWED_ORIGINS into a list."""
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


# Single shared settings instance imported throughout the application.
settings = Settings()
