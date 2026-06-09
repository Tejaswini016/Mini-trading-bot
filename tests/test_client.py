"""Tests for Binance client payloads and error translation."""

from decimal import Decimal
from unittest import TestCase
from unittest.mock import Mock

import requests
from binance.exceptions import BinanceAPIException

from bot.client import BinanceFuturesClient
from bot.exceptions import (
    AuthenticationError,
    ConfigurationError,
    ExchangeAPIError,
    NetworkError,
)


class BinanceFuturesClientTests(TestCase):
    """Exercise the adapter with an injected SDK client."""

    def setUp(self) -> None:
        self.sdk_client = Mock()
        self.sdk_client.futures_create_order.return_value = {
            "orderId": 1,
        }
        self.client = BinanceFuturesClient(
            "test-key",
            "test-secret",
            client=self.sdk_client,
        )

    def test_rejects_missing_credentials(self) -> None:
        with self.assertRaises(ConfigurationError):
            BinanceFuturesClient("", "")

    def test_builds_market_payload(self) -> None:
        self.client.place_market_order(
            "BTCUSDT",
            "BUY",
            Decimal("0.001"),
        )

        self.sdk_client.futures_create_order.assert_called_once_with(
            symbol="BTCUSDT",
            side="BUY",
            type="MARKET",
            quantity="0.001",
            newOrderRespType="RESULT",
        )

    def test_builds_limit_payload(self) -> None:
        self.client.place_limit_order(
            "BTCUSDT",
            "SELL",
            Decimal("0.001"),
            Decimal("120000"),
        )

        self.sdk_client.futures_create_order.assert_called_once_with(
            symbol="BTCUSDT",
            side="SELL",
            type="LIMIT",
            quantity="0.001",
            price="120000",
            timeInForce="GTC",
            newOrderRespType="RESULT",
        )

    def test_builds_stop_limit_payload(self) -> None:
        self.client.place_stop_limit_order(
            "BTCUSDT",
            "SELL",
            Decimal("0.001"),
            Decimal("119000"),
            Decimal("119500"),
        )

        self.sdk_client.futures_create_order.assert_called_once_with(
            symbol="BTCUSDT",
            side="SELL",
            type="STOP",
            quantity="0.001",
            price="119000",
            stopPrice="119500",
            timeInForce="GTC",
        )

    def test_translates_authentication_error(self) -> None:
        response = Mock()
        response.status_code = 401
        response.text = '{"code": -2015, "msg": "Invalid API-key"}'
        response.json.return_value = {
            "code": -2015,
            "msg": "Invalid API-key",
        }
        self.sdk_client.futures_create_order.side_effect = (
            BinanceAPIException(response, 401, response.text)
        )

        with self.assertRaises(AuthenticationError):
            self.client.place_market_order(
                "BTCUSDT",
                "BUY",
                Decimal("1"),
            )

    def test_translates_exchange_error(self) -> None:
        response = Mock()
        response.status_code = 400
        response.text = '{"code": -1121, "msg": "Invalid symbol."}'
        response.json.return_value = {
            "code": -1121,
            "msg": "Invalid symbol.",
        }
        self.sdk_client.futures_create_order.side_effect = (
            BinanceAPIException(response, 400, response.text)
        )

        with self.assertRaises(ExchangeAPIError):
            self.client.place_market_order(
                "INVALID",
                "BUY",
                Decimal("1"),
            )

    def test_translates_network_error(self) -> None:
        self.sdk_client.futures_create_order.side_effect = (
            requests.exceptions.ConnectionError("offline")
        )

        with self.assertRaises(NetworkError):
            self.client.place_market_order(
                "BTCUSDT",
                "BUY",
                Decimal("1"),
            )
