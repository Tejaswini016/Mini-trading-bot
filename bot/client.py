"""Authenticated wrapper around the python-binance Futures client."""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Mapping

import requests
from binance.client import Client
from binance.exceptions import (
    BinanceAPIException,
    BinanceRequestException,
)

from bot.exceptions import (
    AuthenticationError,
    ConfigurationError,
    ExchangeAPIError,
    NetworkError,
)

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"
AUTHENTICATION_ERROR_CODES = {-2014, -2015}


def decimal_to_string(value: Decimal) -> str:
    """Convert a Decimal to non-scientific notation accepted by Binance."""
    return format(value, "f")


class BinanceFuturesClient:
    """Small, testable adapter for Binance USDT-M Futures Testnet."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        *,
        logger: logging.Logger | None = None,
        client: Client | None = None,
    ) -> None:
        """Initialize an authenticated Futures Testnet client."""
        if not api_key.strip() or not api_secret.strip():
            raise ConfigurationError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be configured."
            )

        self._logger = logger or logging.getLogger("trading_bot")
        self._client = client or Client(
            api_key=api_key,
            api_secret=api_secret,
            testnet=True,
            requests_params={"timeout": 10},
            ping=False,
        )

        # Pin the assignment's required USDT-M testnet host explicitly.
        self._client.FUTURES_URL = (
            f"{FUTURES_TESTNET_BASE_URL}/fapi"
        )

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
    ) -> Mapping[str, Any]:
        """Place a USDT-M Futures MARKET order."""
        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": decimal_to_string(quantity),
            "newOrderRespType": "RESULT",
        }
        return self._create_order(payload)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
    ) -> Mapping[str, Any]:
        """Place a good-till-cancelled USDT-M Futures LIMIT order."""
        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": decimal_to_string(quantity),
            "price": decimal_to_string(price),
            "timeInForce": "GTC",
            "newOrderRespType": "RESULT",
        }
        return self._create_order(payload)

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        stop_price: Decimal,
    ) -> Mapping[str, Any]:
        """Place a good-till-cancelled Futures STOP-LIMIT order."""
        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": decimal_to_string(quantity),
            "price": decimal_to_string(price),
            "stopPrice": decimal_to_string(stop_price),
            "timeInForce": "GTC",
        }
        return self._create_order(payload)

    def _create_order(
        self,
        payload: dict[str, Any],
    ) -> Mapping[str, Any]:
        """Submit an order and translate SDK errors into domain exceptions."""
        self._logger.info("API request payload: %s", payload)
        try:
            response = self._client.futures_create_order(**payload)
        except BinanceAPIException as exc:
            self._logger.exception(
                "Binance API failure: code=%s message=%s",
                exc.code,
                exc.message,
            )
            if exc.code in AUTHENTICATION_ERROR_CODES:
                raise AuthenticationError(
                    "Binance authentication failed. Check the testnet API "
                    "key, secret, permissions, and IP restrictions."
                ) from exc
            raise ExchangeAPIError(
                f"Binance rejected the order: {exc.message}"
            ) from exc
        except (
            BinanceRequestException,
            requests.exceptions.RequestException,
        ) as exc:
            self._logger.exception("Network failure while calling Binance")
            raise NetworkError(
                "Could not reach Binance Futures Testnet. Check your network "
                "connection and try again."
            ) from exc

        self._logger.info("API response: %s", response)
        return response
