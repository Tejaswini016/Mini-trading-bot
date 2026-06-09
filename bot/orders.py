"""Order execution orchestration and response formatting."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Protocol

from bot.exceptions import ValidationError
from bot.validators import (
    validate_order_type,
    validate_positive_decimal,
    validate_price,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


class FuturesOrderClient(Protocol):
    """Protocol implemented by the Binance Futures client wrapper."""

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
    ) -> Mapping[str, Any]: ...

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
    ) -> Mapping[str, Any]: ...

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        stop_price: Decimal,
    ) -> Mapping[str, Any]: ...


@dataclass(frozen=True, slots=True)
class OrderRequest:
    """Validated order request passed to the order service."""

    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    stop_price: Decimal | None = None

    @classmethod
    def from_raw(
        cls,
        *,
        symbol: str | None,
        side: str | None,
        order_type: str | None,
        quantity: str | int | float | Decimal | None,
        price: str | int | float | Decimal | None = None,
        stop_price: str | int | float | Decimal | None = None,
    ) -> "OrderRequest":
        """Validate raw CLI-compatible values and construct a request."""
        normalized_type = validate_order_type(order_type)
        return cls(
            symbol=validate_symbol(symbol),
            side=validate_side(side),
            order_type=normalized_type,
            quantity=validate_positive_decimal(quantity, "Quantity"),
            price=validate_price(normalized_type, price),
            stop_price=validate_stop_price(
                normalized_type,
                stop_price,
            ),
        )


@dataclass(frozen=True, slots=True)
class OrderResult:
    """Normalized fields displayed from a Binance order response."""

    order_id: str
    status: str
    executed_quantity: str
    average_price: str

    @classmethod
    def from_response(
        cls,
        response: Mapping[str, Any],
    ) -> "OrderResult":
        """Normalize Binance response fields for stable CLI output."""
        executed_quantity = str(response.get("executedQty", "0"))
        average_price = _calculate_average_price(
            response,
            executed_quantity,
        )
        return cls(
            order_id=str(response.get("orderId", "N/A")),
            status=str(response.get("status", "UNKNOWN")),
            executed_quantity=executed_quantity,
            average_price=average_price,
        )


class OrderService:
    """Dispatch validated requests to the appropriate client method."""

    def __init__(self, client: FuturesOrderClient) -> None:
        self._client = client

    def execute(self, request: OrderRequest) -> OrderResult:
        """Execute one order and return a normalized result."""
        if request.order_type == "MARKET":
            response = self._client.place_market_order(
                request.symbol,
                request.side,
                request.quantity,
            )
        elif request.order_type == "LIMIT":
            if request.price is None:
                raise ValidationError("Price is required for a LIMIT order.")
            response = self._client.place_limit_order(
                request.symbol,
                request.side,
                request.quantity,
                request.price,
            )
        elif request.order_type == "STOP-LIMIT":
            if request.price is None or request.stop_price is None:
                raise ValidationError(
                    "Price and stop price are required for a STOP-LIMIT order."
                )
            response = self._client.place_stop_limit_order(
                request.symbol,
                request.side,
                request.quantity,
                request.price,
                request.stop_price,
            )
        else:
            raise ValidationError(
                f"Unsupported order type: {request.order_type}"
            )

        return OrderResult.from_response(response)


def _calculate_average_price(
    response: Mapping[str, Any],
    executed_quantity: str,
) -> str:
    """Return avgPrice or derive it from cumulative quote and quantity."""
    average_price = response.get("avgPrice")
    if average_price not in (None, ""):
        return str(average_price)

    cumulative_quote = response.get("cumQuote")
    if cumulative_quote is None:
        return "0"

    try:
        quantity = Decimal(executed_quantity)
        if quantity == 0:
            return "0"
        calculated = Decimal(str(cumulative_quote)) / quantity
        return format(calculated.normalize(), "f")
    except (InvalidOperation, ValueError):
        return "0"
