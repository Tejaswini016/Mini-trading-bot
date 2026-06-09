"""Command-line entry point for Binance Futures Testnet orders."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient
from bot.exceptions import TradingBotError, ValidationError
from bot.logging_config import configure_logging
from bot.orders import OrderRequest, OrderResult, OrderService


class FriendlyArgumentParser(argparse.ArgumentParser):
    """Argument parser that reports errors through application exceptions."""

    def error(self, message: str) -> None:
        raise ValidationError(f"Invalid command line: {message}")


def build_parser() -> argparse.ArgumentParser:
    """Build the application argument parser."""
    parser = FriendlyArgumentParser(
        description="Place orders on Binance USDT-M Futures Testnet.",
    )
    parser.add_argument("--symbol", required=True, help="Symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        help="MARKET, LIMIT, or STOP-LIMIT",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        help="Order quantity greater than zero",
    )
    parser.add_argument("--price", help="Required for LIMIT and STOP-LIMIT")
    parser.add_argument(
        "--stop-price",
        help="Trigger price required for STOP-LIMIT",
    )
    return parser


def print_request_summary(request: OrderRequest) -> None:
    """Print the normalized request in the assignment's required format."""
    print("\n---")
    print("## Order Request Summary")
    print(f"Symbol: {request.symbol}")
    print(f"Side: {request.side}")
    print(f"Type: {request.order_type}")
    print(f"Quantity: {request.quantity}")
    print(f"Price: {request.price if request.price is not None else 'N/A'}")
    if request.order_type == "STOP-LIMIT":
        print(f"Stop Price: {request.stop_price}")
    print("---")


def print_order_response(
    result: OrderResult | None,
    *,
    success: bool,
    error_message: str | None = None,
) -> None:
    """Print a successful or failed order response."""
    print("\n## Order Response")
    print(f"Order ID: {result.order_id if result else 'N/A'}")
    print(f"Status: {result.status if result else 'FAILED'}")
    print(
        "Executed Quantity: "
        f"{result.executed_quantity if result else '0'}"
    )
    print(f"Average Price: {result.average_price if result else 'N/A'}")
    if error_message:
        print(f"Message: {error_message}")
    print(f"\nResult: {'SUCCESS' if success else 'FAILED'}")
    print("----------------")


def main(
    argv: Sequence[str] | None = None,
    *,
    client_class: type[BinanceFuturesClient] = BinanceFuturesClient,
) -> int:
    """Parse, validate, and execute one CLI order."""
    logger = configure_logging()
    parser = build_parser()

    try:
        args = parser.parse_args(argv)
        logger.info("Incoming CLI request: %s", vars(args))

        request = OrderRequest.from_raw(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
        print_request_summary(request)

        project_root = Path(__file__).resolve().parent
        load_dotenv(project_root / ".env")
        client = client_class(
            os.getenv("BINANCE_API_KEY", ""),
            os.getenv("BINANCE_API_SECRET", ""),
            logger=logger,
        )
        result = OrderService(client).execute(request)
        print_order_response(result, success=True)
        logger.info(
            "Order completed successfully: order_id=%s status=%s",
            result.order_id,
            result.status,
        )
        return 0
    except ValidationError as exc:
        logger.warning("Validation failure: %s", exc)
        print_order_response(None, success=False, error_message=str(exc))
        return 2
    except TradingBotError as exc:
        logger.error("Order failed: %s", exc, exc_info=True)
        print_order_response(None, success=False, error_message=str(exc))
        return 1
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception:
        logger.exception("Unexpected application failure")
        print_order_response(
            None,
            success=False,
            error_message=(
                "An unexpected error occurred. See logs/trading.log "
                "for details."
            ),
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
