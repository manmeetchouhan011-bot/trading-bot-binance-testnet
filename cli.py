#!/usr/bin/env python3
"""
CLI entry point for the Simplified Trading Bot (Binance Futures Testnet).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

Stop-limit order (bonus):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \\
        --quantity 0.01 --price 59000 --stop-price 59500

API credentials are read from the BINANCE_API_KEY / BINANCE_API_SECRET
environment variables, or can be passed explicitly with --api-key / --api-secret.
"""

import argparse
import os
import sys

from bot.client import BinanceFuturesTestnetClient
from bot.logging_config import setup_logging
from bot.orders import place_order, summarize_request, summarize_response
from bot.validators import ValidationError, build_order_request

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("--stop-price", default=None, dest="stop_price", help="Stop price (required for STOP_LIMIT)")
    parser.add_argument("--time-in-force", default="GTC", dest="time_in_force", help="Default: GTC")

    parser.add_argument("--api-key", default=os.environ.get("BINANCE_API_KEY"), help="Binance Futures Testnet API key")
    parser.add_argument("--api-secret", default=os.environ.get("BINANCE_API_SECRET"), help="Binance Futures Testnet API secret")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"API base URL (default: {DEFAULT_BASE_URL})")
    parser.add_argument("--log-level", default="INFO", help="Console log level (default: INFO)")

    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    logger = setup_logging(args.log_level)

    # 1. Validate input.
    try:
        order = build_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"Invalid input: {exc}")
        return 2

    print(summarize_request(order))
    print()

    # 2. Check credentials.
    if not args.api_key or not args.api_secret:
        logger.error("Missing API credentials.")
        print(
            "Missing API credentials. Set BINANCE_API_KEY / BINANCE_API_SECRET "
            "environment variables, or pass --api-key / --api-secret."
        )
        return 2

    # 3. Build client and place order.
    try:
        client = BinanceFuturesTestnetClient(
            api_key=args.api_key,
            api_secret=args.api_secret,
            base_url=args.base_url,
        )
    except ValueError as exc:
        logger.error("Client initialization failed: %s", exc)
        print(f"Client initialization failed: {exc}")
        return 2

    result = place_order(client, order)
    print()
    print(summarize_response(result))

    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
