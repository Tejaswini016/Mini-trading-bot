"""Tests for order dispatch and Binance response normalization."""

from decimal import Decimal
from typing import Any
from unittest import TestCase
from unittest.mock import Mock

from bot.orders import OrderRequest, OrderResult, OrderService


class OrderServiceTests(TestCase):
    """Verify each supported request reaches the correct client method."""

    def setUp(self) -> None:
        self.client = Mock()
        self.response: dict[str, Any] = {
            "orderId": 12345,
            "status": "FILLED",
            "executedQty": "0.001",
            "avgPrice": "70000.50",
        }
        self.client.place_market_order.return_value = self.response
        self.client.place_limit_order.return_value = self.response
        self.client.place_stop_limit_order.return_value = self.response
        self.service = OrderService(self.client)

    def test_dispatches_market_order(self) -> None:
        request = OrderRequest(
            "BTCUSDT",
            "BUY",
            "MARKET",
            Decimal("0.001"),
        )

        result = self.service.execute(request)

        self.client.place_market_order.assert_called_once_with(
            "BTCUSDT",
            "BUY",
            Decimal("0.001"),
        )
        self.assertEqual(result.order_id, "12345")

    def test_dispatches_limit_order(self) -> None:
        request = OrderRequest(
            "BTCUSDT",
            "SELL",
            "LIMIT",
            Decimal("0.001"),
            Decimal("120000"),
        )

        self.service.execute(request)

        self.client.place_limit_order.assert_called_once_with(
            "BTCUSDT",
            "SELL",
            Decimal("0.001"),
            Decimal("120000"),
        )

    def test_dispatches_stop_limit_order(self) -> None:
        request = OrderRequest(
            "BTCUSDT",
            "SELL",
            "STOP-LIMIT",
            Decimal("0.001"),
            Decimal("119000"),
            Decimal("119500"),
        )

        self.service.execute(request)

        self.client.place_stop_limit_order.assert_called_once_with(
            "BTCUSDT",
            "SELL",
            Decimal("0.001"),
            Decimal("119000"),
            Decimal("119500"),
        )


class OrderResultTests(TestCase):
    """Verify response defaults and calculated average price."""

    def test_uses_exchange_average_price(self) -> None:
        result = OrderResult.from_response(
            {
                "orderId": 7,
                "status": "FILLED",
                "executedQty": "2",
                "avgPrice": "100.25",
            }
        )

        self.assertEqual(result.average_price, "100.25")

    def test_calculates_average_price_when_missing(self) -> None:
        result = OrderResult.from_response(
            {
                "orderId": 8,
                "status": "FILLED",
                "executedQty": "2",
                "cumQuote": "201",
            }
        )

        self.assertEqual(result.average_price, "100.5")

    def test_handles_unfilled_order(self) -> None:
        result = OrderResult.from_response(
            {
                "orderId": 9,
                "status": "NEW",
                "executedQty": "0",
                "cumQuote": "0",
            }
        )

        self.assertEqual(result.average_price, "0")
