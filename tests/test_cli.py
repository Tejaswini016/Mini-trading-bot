"""Tests for command-line success and validation failure behavior."""

import io
import os
from contextlib import redirect_stdout
from typing import Any
from unittest import TestCase
from unittest.mock import patch

from cli import main


class FakeClient:
    """Deterministic client used by CLI tests."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        **_: Any,
    ) -> None:
        if not api_key or not api_secret:
            raise AssertionError("Test credentials were not supplied")

    def place_market_order(self, *_: Any) -> dict[str, Any]:
        return {
            "orderId": 42,
            "status": "FILLED",
            "executedQty": "0.001",
            "avgPrice": "70000",
        }

    def place_limit_order(self, *_: Any) -> dict[str, Any]:
        return {
            "orderId": 43,
            "status": "NEW",
            "executedQty": "0",
            "avgPrice": "0",
        }

    def place_stop_limit_order(self, *_: Any) -> dict[str, Any]:
        return {
            "orderId": 44,
            "status": "NEW",
            "executedQty": "0",
            "avgPrice": "0",
        }


class CliTests(TestCase):
    """Verify exit codes and required console sections."""

    @patch.dict(
        os.environ,
        {
            "BINANCE_API_KEY": "test-key",
            "BINANCE_API_SECRET": "test-secret",
        },
    )
    def test_market_success(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = main(
                [
                    "--symbol",
                    "BTCUSDT",
                    "--side",
                    "BUY",
                    "--type",
                    "MARKET",
                    "--quantity",
                    "0.001",
                ],
                client_class=FakeClient,
            )

        self.assertEqual(exit_code, 0)
        self.assertIn("## Order Request Summary", output.getvalue())
        self.assertIn("Order ID: 42", output.getvalue())
        self.assertIn("Result: SUCCESS", output.getvalue())

    def test_invalid_quantity_returns_validation_exit_code(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = main(
                [
                    "--symbol",
                    "BTCUSDT",
                    "--side",
                    "BUY",
                    "--type",
                    "MARKET",
                    "--quantity",
                    "0",
                ],
                client_class=FakeClient,
            )

        self.assertEqual(exit_code, 2)
        self.assertIn("Quantity must be greater than 0", output.getvalue())
        self.assertIn("Result: FAILED", output.getvalue())

    def test_missing_required_argument_is_user_friendly(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = main(
                ["--symbol", "BTCUSDT"],
                client_class=FakeClient,
            )

        self.assertEqual(exit_code, 2)
        self.assertIn("Invalid command line", output.getvalue())
