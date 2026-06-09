"""Validation and normalization functions for CLI order input."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from bot.exceptions import ValidationError

SUPPORTED_SIDES = frozenset({"BUY", "SELL"})
SUPPORTED_ORDER_TYPES = frozenset({"MARKET", "LIMIT", "STOP-LIMIT"})


def validate_symbol(value: str | None) -> str:
    """Return an uppercase Binance symbol or raise ``ValidationError``."""
    symbol = (value or "").strip().upper()
    if not symbol:
        raise ValidationError("Symbol must not be empty.")
    if not symbol.isalnum():
        raise ValidationError(
            "Symbol may contain only letters and numbers, for example BTCUSDT."
        )
    return symbol


def validate_side(value: str | None) -> str:
    """Validate and normalize the order side."""
    side = (value or "").strip().upper()
    if side not in SUPPORTED_SIDES:
        raise ValidationError("Side must be BUY or SELL.")
    return side


def validate_order_type(value: str | None) -> str:
    """Validate and normalize the supported order type."""
    order_type = (value or "").strip().upper()
    if order_type not in SUPPORTED_ORDER_TYPES:
        raise ValidationError("Type must be MARKET, LIMIT, or STOP-LIMIT.")
    return order_type


def validate_positive_decimal(
    value: str | int | float | Decimal | None,
    field_name: str,
) -> Decimal:
    """Parse a positive finite decimal without binary float conversion."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"{field_name} is required.")

    try:
        decimal_value = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValidationError(
            f"{field_name} must be a valid number."
        ) from None

    if not decimal_value.is_finite() or decimal_value <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return decimal_value


def validate_price(
    order_type: str,
    value: str | int | float | Decimal | None,
) -> Decimal | None:
    """Validate price requirements for an order type."""
    if order_type in {"LIMIT", "STOP-LIMIT"}:
        return validate_positive_decimal(value, "Price")
    if value is not None:
        raise ValidationError("Price must not be supplied for a MARKET order.")
    return None


def validate_stop_price(
    order_type: str,
    value: str | int | float | Decimal | None,
) -> Decimal | None:
    """Validate stop-price requirements for a STOP-LIMIT order."""
    if order_type == "STOP-LIMIT":
        return validate_positive_decimal(value, "Stop price")
    if value is not None:
        raise ValidationError(
            "Stop price is only valid for a STOP-LIMIT order."
        )
    return None
