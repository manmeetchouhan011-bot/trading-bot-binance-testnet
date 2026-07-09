#!/usr/bin/env python3
"""
Generates illustrative sample log output by mocking the HTTP layer.

This is ONLY here to show what a real run's logs/console output look like,
since this environment has no network access to Binance's servers.
When you run cli.py yourself against your own Testnet account, real
logs will be written to logs/trading_bot.log exactly in this format.
"""

from unittest.mock import patch, MagicMock

from bot.client import BinanceFuturesTestnetClient
from bot.orders import place_order, summarize_request, summarize_response
from bot.validators import build_order_request


def fake_response(payload, status_code=200):
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.json.return_value = payload
    return mock_resp


def run_market_order():
    order = build_order_request(
        symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.01
    )
    print(summarize_request(order))
    client = BinanceFuturesTestnetClient(api_key="TESTKEY", api_secret="TESTSECRET")

    fake_payload = {
        "orderId": 4384112233,
        "symbol": "BTCUSDT",
        "status": "FILLED",
        "clientOrderId": "abc123",
        "price": "0",
        "avgPrice": "60123.40",
        "origQty": "0.01",
        "executedQty": "0.01",
        "side": "BUY",
        "type": "MARKET",
    }
    with patch.object(client.session, "request", return_value=fake_response(fake_payload)):
        result = place_order(client, order)
    print()
    print(summarize_response(result))


def run_limit_order():
    order = build_order_request(
        symbol="BTCUSDT", side="SELL", order_type="LIMIT", quantity=0.01, price=61000
    )
    print(summarize_request(order))
    client = BinanceFuturesTestnetClient(api_key="TESTKEY", api_secret="TESTSECRET")

    fake_payload = {
        "orderId": 4384112240,
        "symbol": "BTCUSDT",
        "status": "NEW",
        "clientOrderId": "def456",
        "price": "61000.00",
        "avgPrice": "0.00",
        "origQty": "0.01",
        "executedQty": "0.00",
        "side": "SELL",
        "type": "LIMIT",
        "timeInForce": "GTC",
    }
    with patch.object(client.session, "request", return_value=fake_response(fake_payload)):
        result = place_order(client, order)
    print()
    print(summarize_response(result))


if __name__ == "__main__":
    print("=" * 60)
    print("SAMPLE 1: MARKET order")
    print("=" * 60)
    run_market_order()
    print()
    print("=" * 60)
    print("SAMPLE 2: LIMIT order")
    print("=" * 60)
    run_limit_order()
