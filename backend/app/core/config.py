"""
Application configuration using Pydantic Settings.

This module defines all configuration parameters for the application,
loading from environment variables and .env files.
"""

import secrets
from typing import Any, Dict, List, Optional, Union

from pydantic import EmailStr, HttpUrl, PostgresDsn, field_validator
from pydantic_settings import (
    BaseSettings, SettingsConfigDict
)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # Application Settings
    PROJECT_NAME: str = "DipBot API"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "Cryptocurrency Trading Bot API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # API Settings
    API_V1_STR: str = "/api/v1"

    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    SHUTDOWN_TIMEOUT: int = 30  # seconds

    # Security Settings
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ENCRYPTION_KEY: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"
    BCRYPT_ROUNDS: int = 12

    # CORS Settings
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(
        cls, v: Union[str, List[str]]
    ) -> Union[List[str], str]:
        """Parse CORS origins from string or list."""
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    ALLOWED_HOSTS: List[str] = ["*"]

    # Database Settings
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "dipbot_user"
    POSTGRES_PASSWORD: str = "dipbot_pass"
    POSTGRES_DB: str = "dipbot"

    DATABASE_URL: Optional[PostgresDsn] = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(
        cls, v: Optional[str], values: Dict[str, Any]
    ) -> Any:
        """Construct database URL from components."""
        if isinstance(v, str):
            return v
        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=values.data.get("POSTGRES_USER"),
            password=values.data.get("POSTGRES_PASSWORD"),
            host=values.data.get("POSTGRES_HOST"),
            port=values.data.get("POSTGRES_PORT"),
            path=values.data.get("POSTGRES_DB"),
        )

    # Database Pool Settings
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # Redis Settings
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = "dipbot_redis_pass"
    REDIS_DB: int = 0
    REDIS_DECODE_RESPONSES: bool = True
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_CONNECTION_POOL_MAX_CONNECTIONS: int = 50

    @property
    def redis_url(self) -> str:
        """Construct Redis URL."""
        if self.REDIS_PASSWORD:
            return (
                f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:"
                f"{self.REDIS_PORT}/{self.REDIS_DB}"
            )
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # Celery Settings
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    @field_validator("CELERY_BROKER_URL", mode="before")
    @classmethod
    def assemble_celery_broker(
        cls, v: Optional[str], values: Dict[str, Any]
    ) -> str:
        """Construct Celery broker URL."""
        if v:
            return v
        redis_password = values.data.get("REDIS_PASSWORD", "")
        redis_host = values.data.get("REDIS_HOST", "localhost")
        redis_port = values.data.get("REDIS_PORT", 6379)
        if redis_password:
            return f"redis://:{redis_password}@{redis_host}:{redis_port}/1"
        return f"redis://{redis_host}:{redis_port}/1"

    # Email Settings
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    EMAIL_FROM: Optional[EmailStr] = None
    EMAIL_FROM_NAME: Optional[str] = "DipBot"

    # Logging Settings
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" or "text"
    LOG_FILE: Optional[str] = "logs/dipbot.log"

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000

    # Exchange Settings (Bybit)
    BYBIT_API_KEY: Optional[str] = None
    BYBIT_API_SECRET: Optional[str] = None
    BYBIT_TESTNET: bool = True
    BYBIT_BASE_URL: Optional[str] = None
    BYBIT_WS_URL: Optional[str] = None

    @property
    def bybit_base_url(self) -> str:
        """Get Bybit API base URL."""
        if self.BYBIT_BASE_URL:
            return self.BYBIT_BASE_URL
        if self.BYBIT_TESTNET:
            return "https://api-testnet.bybit.com"
        return "https://api.bybit.com"

    @property
    def bybit_ws_url(self) -> str:
        """Get Bybit WebSocket URL."""
        if self.BYBIT_WS_URL:
            return self.BYBIT_WS_URL
        if self.BYBIT_TESTNET:
            return "wss://stream-testnet.bybit.com/v5/public/spot"
        return "wss://stream.bybit.com/v5/public/spot"

    # Trading Settings
    MAX_POSITION_SIZE: float = 1000.0  # USD
    MAX_DAILY_TRADES: int = 50
    STOP_LOSS_PERCENTAGE: float = 2.0
    TAKE_PROFIT_PERCENTAGE: float = 5.0
    ENABLE_PAPER_TRADING: bool = True
    TRADING_INTERVAL_SECONDS: int = 60
    MIN_VOLUME_USD: float = 10000.0

    # Strategy Settings
    DIP_THRESHOLD_PERCENTAGE: float = 5.0
    RSI_OVERSOLD_THRESHOLD: float = 30.0
    RSI_OVERBOUGHT_THRESHOLD: float = 70.0

    # Notification Settings
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None
    DISCORD_WEBHOOK_URL: Optional[HttpUrl] = None
    SLACK_WEBHOOK_URL: Optional[HttpUrl] = None

    # Monitoring Settings
    SENTRY_DSN: Optional[HttpUrl] = None
    SENTRY_ENVIRONMENT: Optional[str] = None
    SENTRY_TRACES_SAMPLE_RATE: float = 0.1

    # OpenTelemetry Settings
    OTEL_EXPORTER_OTLP_ENDPOINT: Optional[str] = None
    OTEL_SERVICE_NAME: str = "dipbot"
    OTEL_TRACES_ENABLED: bool = False
    OTEL_METRICS_ENABLED: bool = False

    # Feature Flags
    ENABLE_WEBSOCKET: bool = True
    ENABLE_METRICS: bool = True
    ENABLE_NOTIFICATIONS: bool = True
    ENABLE_AUTO_TRADING: bool = False

    # Test Settings
    TESTING: bool = False
    TEST_DATABASE_URL: Optional[PostgresDsn] = None

    class Config:
        """Pydantic config."""

        env_file = ".env"
        case_sensitive = True

        # JSON Schema customization
        json_schema_extra = {
            "example": {
                "PROJECT_NAME": "DipBot API",
                "ENVIRONMENT": "development",
                "DATABASE_URL": "postgresql://user:pass@localhost/db",
                "REDIS_HOST": "localhost",
                "SECRET_KEY": "your-secret-key-here"
            }
        }


# Create settings instance
settings = Settings()
