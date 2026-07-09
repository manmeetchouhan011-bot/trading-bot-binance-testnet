"""
Thin wrapper around the Binance Futures Testnet (USDT-M) REST API.

Implemented with plain `requests` + manual HMAC-SHA256 signing rather than
the python-binance library, so the signing/auth mechanics are explicit and
there's a single, easily-testable place where all HTTP calls happen.

Docs: https://binance-docs.github.io/apidocs/futures/en/
Testnet base URL: https://testnet.binancefuture.com
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger()


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, payload: Any):
        self.status_code = status_code
        self.payload = payload
        super().__init__(f"Binance API error [{status_code}]: {payload}")


class BinanceNetworkError(Exception):
    """Raised when the request could not reach Binance at all (timeout, DNS, etc.)."""


class BinanceFuturesTestnetClient:
    """
    Minimal client for placing and inspecting orders on Binance Futures Testnet.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        timeout: int = 10,
        recv_window: int = 5000,
    ):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must both be provided.")

        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals ---------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = self.recv_window
        query = urlencode(params, doseq=True)
        signature = hmac.new(self.api_secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, params: Optional[Dict[str, Any]] = None, signed: bool = False):
        params = params or {}
        url = self.base_url + path

        if signed:
            params = self._sign(params)

        # Redact secrets before logging.
        safe_params = {k: v for k, v in params.items() if k != "signature"}
        logger.info("REQUEST %s %s params=%s", method, path, safe_params)

        try:
            response = self.session.request(method, url, params=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR on %s %s: %s", method, path, exc)
            raise BinanceNetworkError(str(exc)) from exc

        try:
            payload = response.json()
        except ValueError:
            payload = response.text

        if response.status_code != 200:
            logger.error("RESPONSE %s %s -> HTTP %s | %s", method, path, response.status_code, payload)
            raise BinanceAPIError(response.status_code, payload)

        logger.info("RESPONSE %s %s -> HTTP %s | %s", method, path, response.status_code, payload)
        return payload

    # -- public endpoints ----------------------------------------------------

    def ping(self):
        """Test connectivity to the Rest API (unsigned)."""
        return self._request("GET", "/fapi/v1/ping")

    def get_symbol_price(self, symbol: str):
        """Latest price for a symbol (unsigned)."""
        return self._request("GET", "/fapi/v1/ticker/price", {"symbol": symbol})

    # -- trading endpoints (signed) ------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place an order on the USDT-M Futures Testnet.

        MARKET orders omit price/timeInForce.
        LIMIT orders require price + timeInForce.
        STOP_LIMIT (Binance name: STOP) orders require stopPrice + price.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP" if order_type == "STOP_LIMIT" else order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP_LIMIT":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force

        return self._request("POST", "/fapi/v1/order", params, signed=True)

    def get_order(self, symbol: str, order_id: int):
        """Query a specific order's current status."""
        return self._request(
            "GET", "/fapi/v1/order", {"symbol": symbol, "orderId": order_id}, signed=True
        )

    def get_account_balance(self):
        """Futures account balance (signed) — useful for a quick sanity check."""
        return self._request("GET", "/fapi/v2/balance", signed=True)
