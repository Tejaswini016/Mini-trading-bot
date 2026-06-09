"""Application-specific exception hierarchy."""


class TradingBotError(Exception):
    """Base exception for user-facing trading bot errors."""


class ConfigurationError(TradingBotError):
    """Raised when required application configuration is invalid."""


class ValidationError(TradingBotError):
    """Raised when an order request fails local validation."""


class AuthenticationError(TradingBotError):
    """Raised when Binance rejects the configured credentials."""


class ExchangeAPIError(TradingBotError):
    """Raised when Binance rejects a validly formed API request."""


class NetworkError(TradingBotError):
    """Raised when Binance cannot be reached."""
