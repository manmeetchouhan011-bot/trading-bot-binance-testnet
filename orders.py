"""
Order placement logic: sits between the CLI and the API client.

Responsible for:
- turning a validated OrderRequest into an API call
- formatting a human-readable summary of the request and the response
- translating client/API exceptions into a single OrderPlacementError
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional

from bot.client import BinanceAPIError, BinanceFuturesTestnetClient, BinanceNetworkError
from bot.logging_config import get_logger
from bot.validators import OrderRequest

logger = get_logger()


class OrderPlacementError(Exception):
    """Raised when an order could not be placed, wrapping the root cause."""


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int]
    status: Optional[str]
    executed_qty: Optional[str]
    avg_price: Optional[str]
    raw_response: Optional[Dict[str, Any]]
    error: Optional[str] = None


def summarize_request(order: OrderRequest) -> str:
    lines = [
        "Order Request Summary",
        "----------------------",
        f"Symbol     : {order.symbol}",
        f"Side       : {order.side}",
        f"Type       : {order.order_type}",
        f"Quantity   : {order.quantity}",
    ]
    if order.price is not None:
        lines.append(f"Price      : {order.price}")
    if order.stop_price is not None:
        lines.append(f"Stop Price : {order.stop_price}")
    if order.order_type in ("LIMIT", "STOP_LIMIT"):
        lines.append(f"TimeInForce: {order.time_in_force}")
    return "\n".join(lines)


def summarize_response(result: OrderResult) -> str:
    if not result.success:
        return f"FAILED: {result.error}"

    lines = [
        "Order Response",
        "---------------",
        f"orderId     : {result.order_id}",
        f"status      : {result.status}",
        f"executedQty : {result.executed_qty}",
        f"avgPrice    : {result.avg_price}",
        "SUCCESS: order placed.",
    ]
    return "\n".join(lines)


def place_order(client: BinanceFuturesTestnetClient, order: OrderRequest) -> OrderResult:
    """
    Place the given order via the client and normalize the result.
    Never raises for expected failure modes (API/network errors) — instead
    returns an OrderResult with success=False so the CLI layer can decide
    how to present it and what exit code to use.
    """
    logger.info("Placing order: %s", order)
    try:
        response = client.place_order(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
            time_in_force=order.time_in_force,
        )
    except BinanceAPIError as exc:
        logger.error("Order rejected by API: %s", exc)
        return OrderResult(
            success=False,
            order_id=None,
            status=None,
            executed_qty=None,
            avg_price=None,
            raw_response=exc.payload if isinstance(exc.payload, dict) else None,
            error=f"API error (HTTP {exc.status_code}): {exc.payload}",
        )
    except BinanceNetworkError as exc:
        logger.error("Order failed due to network error: %s", exc)
        return OrderResult(
            success=False,
            order_id=None,
            status=None,
            executed_qty=None,
            avg_price=None,
            raw_response=None,
            error=f"Network error: {exc}",
        )

    return OrderResult(
        success=True,
        order_id=response.get("orderId"),
        status=response.get("status"),
        executed_qty=response.get("executedQty"),
        avg_price=response.get("avgPrice"),
        raw_response=response,
    )
