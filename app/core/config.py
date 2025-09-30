"""
Configuration management for Spectra backend.
"""

import os
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # Application
    app_name: str = Field(default="Spectra", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")
    environment: str = Field(default="development", description="Environment (development, production)")
    debug: bool = Field(default=True, description="Debug mode")

    # API
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: Optional[str] = Field(default=None, description="PostgreSQL database URL")
    database_echo: bool = Field(default=False, description="Echo SQL queries")

    # Security & JWT
    secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        description="Secret key for JWT tokens",
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiration in minutes")
    refresh_token_expire_days: int = Field(default=7, description="Refresh token expiration in days")

    # External APIs
    coingecko_api_url: str = "https://api.coingecko.com/api/v3"
    coin_gecko_api_key: Optional[str] = Field(default=None, description="CoinGecko API key")
    alpha_vantage_api_key: Optional[str] = Field(default=None, description="AlphaVantage API key")
    alphavantage_api_key: Optional[str] = Field(default=None, description="AlphaVantage API key (alias)")
    finnhub_api_key: Optional[str] = Field(default=None, description="Finnhub API key")

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }

    @property
    def db_url(self) -> str:
        """Get database URL with fallback to SQLite for development."""
        if self.database_url:
            return self.database_url

        # Default SQLite for development
        db_path = os.path.join(os.getcwd(), "data", "lumina.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        return f"sqlite:///{db_path}"


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
