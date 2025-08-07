"""
Custom exception classes for DipBot application.

This module defines custom exceptions used throughout the application.
"""

from typing import Any, Dict, Optional


class DipBotException(Exception):
    """Base exception class for DipBot application."""

    def __init__(
        self,
        message: str,
        error_code: str = "DIPBOT_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize DipBot exception.

        Args:
            message: Error message
            error_code: Application-specific error code
            status_code: HTTP status code
            details: Additional error details
        """
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary representation."""
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details
        }


class AuthenticationError(DipBotException):
    """Exception raised for authentication failures."""

    def __init__(
        self,
        message: str = "Authentication failed",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_ERROR",
            status_code=401,
            details=details
        )


class AuthorizationError(DipBotException):
    """Exception raised for authorization failures."""

    def __init__(
        self,
        message: str = "Insufficient permissions",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="AUTHORIZATION_ERROR",
            status_code=403,
            details=details
        )


class ValidationError(DipBotException):
    """Exception raised for validation failures."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=422,
            details=details
        )


class NotFoundError(DipBotException):
    """Exception raised when a resource is not found."""

    def __init__(self, resource: str, identifier: Any = None):
        message = f"{resource} not found"
        if identifier:
            message = (
                f"{resource} with identifier '{identifier}' not found"
            )

        super().__init__(
            message=message,
            error_code="NOT_FOUND",
            status_code=404,
            details={
                "resource": resource,
                "identifier": str(identifier) if identifier else None
            }
        )


class ConflictError(DipBotException):
    """Exception raised for resource conflicts."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="CONFLICT",
            status_code=409,
            details=details
        )


class ExternalServiceError(DipBotException):
    """Exception raised for external service failures."""

    def __init__(
        self,
        service: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=f"{service} error: {message}",
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=503,
            details={"service": service, **(details or {})}
        )


class RateLimitError(DipBotException):
    """Exception raised when rate limit is exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[int] = None
    ):
        details = {}
        if retry_after:
            details["retry_after"] = retry_after

        super().__init__(
            message=message,
            error_code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            details=details
        )


class DatabaseError(DipBotException):
    """Exception raised for database operation failures."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=f"Database error: {message}",
            error_code="DATABASE_ERROR",
            status_code=500,
            details=details
        )


class TradingError(DipBotException):
    """Exception raised for trading operation failures."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=f"Trading error: {message}",
            error_code="TRADING_ERROR",
            status_code=400,
            details=details
        )


class InsufficientFundsError(TradingError):
    """Exception raised when there are insufficient funds for a trade."""

    def __init__(
        self,
        required: float,
        available: float,
        currency: str = "USD"
    ):
        super().__init__(
            message=(
                f"Insufficient funds: required {required} {currency}, "
                f"available {available} {currency}"
            ),
            details={
                "required": required,
                "available": available,
                "currency": currency
            }
        )


class OrderError(TradingError):
    """Exception raised for order-related failures."""

    def __init__(
        self,
        order_id: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=f"Order {order_id}: {message}",
            details={"order_id": order_id, **(details or {})}
        )


class StrategyError(DipBotException):
    """Exception raised for strategy-related failures."""

    def __init__(
        self,
        strategy: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=f"Strategy '{strategy}' error: {message}",
            error_code="STRATEGY_ERROR",
            status_code=400,
            details={"strategy": strategy, **(details or {})}
        )


class WebSocketError(DipBotException):
    """Exception raised for WebSocket-related failures."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=f"WebSocket error: {message}",
            error_code="WEBSOCKET_ERROR",
            status_code=400,
            details=details
        )
