"""
Structured logging configuration.

This module sets up structured logging using loguru.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict

from loguru import logger

from app.core.config import settings

# Remove default logger
logger.remove()


def serialize(record: Dict[str, Any]) -> str:
    """
    Serialize log record to JSON.

    Args:
        record: Log record dictionary

    Returns:
        str: JSON serialized log record
    """
    subset = {
        "timestamp": record["time"].isoformat(),
        "level": record["level"].name,
        "message": record["message"],
        "module": record["module"],
        "function": record["function"],
        "line": record["line"],
    }

    # Add extra fields
    if record.get("extra"):
        subset.update(record["extra"])

    # Add exception info if present
    if record.get("exception"):
        subset["exception"] = {
            "type": record["exception"].type.__name__,
            "value": str(record["exception"].value),
            "traceback": record["exception"].traceback,
        }

    return json.dumps(subset)


def formatter(record: Dict[str, Any]) -> str:
    """
    Format log record for output.

    Args:
        record: Log record dictionary

    Returns:
        str: Formatted log string
    """
    if settings.LOG_FORMAT == "json":
        # JSON format for production
        record["extra"]["serialized"] = serialize(record)
        return "{extra[serialized]}\n"
    else:
        # Human-readable format for development
        format_string = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:"
            "<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )

        # Add extra fields if present
        if record.get("extra"):
            extra_str = " | ".join(
                f"{k}={v}" for k, v in record["extra"].items()
            )
            format_string += f" | <dim>{extra_str}</dim>"

        return format_string + "\n"


# Configure console logging
logger.add(
    sys.stdout,
    format=formatter,
    level=settings.LOG_LEVEL,
    colorize=settings.LOG_FORMAT != "json",
    backtrace=settings.DEBUG,
    diagnose=settings.DEBUG,
    enqueue=True,  # Thread-safe logging
)

# Configure file logging if enabled
if settings.LOG_FILE:
    log_path = Path(settings.LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        settings.LOG_FILE,
        format=formatter,
        level=settings.LOG_LEVEL,
        rotation="100 MB",  # Rotate when file reaches 100MB
        retention="30 days",  # Keep logs for 30 days
        compression="zip",  # Compress rotated logs
        backtrace=settings.DEBUG,
        diagnose=settings.DEBUG,
        enqueue=True,
    )


# Add Sentry integration if configured
if settings.SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.loguru import LoguruIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

    sentry_sdk.init(
        dsn=str(settings.SENTRY_DSN),
        environment=(
            settings.SENTRY_ENVIRONMENT or settings.ENVIRONMENT
        ),
        traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
        integrations=[
            LoguruIntegration(),
            SqlalchemyIntegration(),
        ],
    )

    logger.info("Sentry integration initialized")


# Utility functions for structured logging
def log_request(request_id: str, method: str, path: str, **kwargs):
    """Log HTTP request with structured data."""
    logger.bind(
        request_id=request_id,
        method=method,
        path=path,
        **kwargs
    ).info("HTTP Request")


def log_response(
    request_id: str, status_code: int, duration: float, **kwargs
):
    """Log HTTP response with structured data."""
    logger.bind(
        request_id=request_id,
        status_code=status_code,
        duration=duration,
        **kwargs
    ).info("HTTP Response")


def log_error(error: Exception, request_id: str = None, **kwargs):
    """Log error with structured data."""
    logger.bind(
        request_id=request_id,
        error_type=type(error).__name__,
        **kwargs
    ).error(f"Error: {str(error)}", exc_info=True)


def log_trade(
    trade_type: str, symbol: str, amount: float, price: float, **kwargs
):
    """Log trading activity with structured data."""
    logger.bind(
        trade_type=trade_type,
        symbol=symbol,
        amount=amount,
        price=price,
        **kwargs
    ).info("Trade executed")


# Export logger instance
__all__ = ["logger", "log_request", "log_response", "log_error", "log_trade"]
