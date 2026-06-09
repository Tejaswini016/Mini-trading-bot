"""Tests for request validation and normalization."""

from decimal import Decimal
from unittest import TestCase

from bot.exceptions import ValidationError
from bot.orders import OrderRequest


class OrderRequestValidationTests(TestCase):
    """Cover supported order types and invalid input."""

    def test_market_request_is_normalized(self) -> None:
        request = OrderRequest.from_raw(
            symbol=" btcusdt ",
            side="buy",
            order_type="market",
            quantity="0.001",
        )

        self.assertEqual(request.symbol, "BTCUSDT")
        self.assertEqual(request.side, "BUY")
        self.assertEqual(request.order_type, "MARKET")
        self.assertEqual(request.quantity, Decimal("0.001"))
        self.assertIsNone(request.price)

    def test_limit_requires_price(self) -> None:
        with self.assertRaisesRegex(
            ValidationError,
            "Price is required",
        ):
            OrderRequest.from_raw(
                symbol="BTCUSDT",
                side="SELL",
                order_type="LIMIT",
                quantity="0.001",
            )

    def test_stop_limit_requires_stop_price(self) -> None:
        with self.assertRaisesRegex(
            ValidationError,
            "Stop price is required",
        ):
            OrderRequest.from_raw(
                symbol="BTCUSDT",
                side="SELL",
                order_type="STOP-LIMIT",
                quantity="0.001",
                price="120000",
            )

    def test_quantity_must_be_positive_and_finite(self) -> None:
        for invalid_quantity in ("0", "-1", "NaN", "Infinity", "abc"):
            with self.subTest(quantity=invalid_quantity):
                with self.assertRaises(ValidationError):
                    OrderRequest.from_raw(
                        symbol="BTCUSDT",
                        side="BUY",
                        order_type="MARKET",
                        quantity=invalid_quantity,
                    )

    def test_rejects_invalid_symbol_side_and_type(self) -> None:
        invalid_fields = (
            {"symbol": "", "side": "BUY", "order_type": "MARKET"},
            {
                "symbol": "BTC/USDT",
                "side": "BUY",
                "order_type": "MARKET",
            },
            {"symbol": "BTCUSDT", "side": "HOLD", "order_type": "MARKET"},
            {"symbol": "BTCUSDT", "side": "BUY", "order_type": "TRAILING"},
        )
        for fields in invalid_fields:
            with self.subTest(fields=fields):
                with self.assertRaises(ValidationError):
                    OrderRequest.from_raw(
                        quantity="1",
                        **fields,
                    )

    def test_market_rejects_price_and_stop_price(self) -> None:
        with self.assertRaises(ValidationError):
            OrderRequest.from_raw(
                symbol="BTCUSDT",
                side="BUY",
                order_type="MARKET",
                quantity="1",
                price="100",
            )

        with self.assertRaises(ValidationError):
            OrderRequest.from_raw(
                symbol="BTCUSDT",
                side="BUY",
                order_type="MARKET",
                quantity="1",
                stop_price="100",
            )
