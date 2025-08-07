"""Bybit REST API client implementation."""
import asyncio
import hashlib
import hmac
import time
from functools import wraps
from typing import Any, Dict, List, Optional, Union

import aiohttp
from loguru import logger

from app.core.config import settings


def rate_limit(calls: int = 10, period: int = 1):
    """Rate limiting decorator."""
    def decorator(func):
        calls_made = []

        @wraps(func)
        async def wrapper(*args, **kwargs):
            now = time.time()
            # Remove old calls outside the period
            nonlocal calls_made
            calls_made = [
                call_time for call_time in calls_made
                if now - call_time < period
            ]

            if len(calls_made) >= calls:
                sleep_time = period - (now - calls_made[0])
                if sleep_time > 0:
                    logger.debug(
                        f"Rate limit reached, sleeping for {sleep_time:.2f}s"
                    )
                    await asyncio.sleep(sleep_time)
                    calls_made = []

            calls_made.append(now)
            return await func(*args, **kwargs)

        return wrapper
    return decorator


class BybitClient:
    """Bybit REST API client with rate limiting and retry logic."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        testnet: bool = False,
        mock_mode: bool = False,
        timeout: int = 30
    ):
        """Initialize Bybit client."""
        self.api_key = api_key or settings.BYBIT_API_KEY
        self.api_secret = api_secret or settings.BYBIT_API_SECRET
        self.testnet = testnet
        self.mock_mode = mock_mode
        self.timeout = timeout

        if testnet:
            self.base_url = "https://api-testnet.bybit.com"
        else:
            self.base_url = "https://api.bybit.com"

        self.session: Optional[aiohttp.ClientSession] = None
        self._request_id = 0

        logger.info(
            f"Initialized BybitClient (testnet={testnet}, mock={mock_mode})"
        )

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    async def connect(self):
        """Create aiohttp session."""
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            )

    async def close(self):
        """Close aiohttp session."""
        if self.session:
            await self.session.close()
            self.session = None

    def _generate_signature(self, params: Dict[str, Any]) -> str:
        """Generate request signature."""
        param_str = "&".join([f"{k}={v}" for k, v in sorted(params.items())])
        return hmac.new(
            self.api_secret.encode("utf-8"),
            param_str.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        return {
            "Content-Type": "application/json",
            "X-BAPI-API-KEY": self.api_key,
            "X-BAPI-TIMESTAMP": str(int(time.time() * 1000)),
            "X-BAPI-RECV-WINDOW": "5000"
        }

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
        retry_count: int = 3
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        if self.mock_mode:
            return self._get_mock_response(method, endpoint, params)

        if not self.session:
            await self.connect()

        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()

        if signed and params:
            params["timestamp"] = headers["X-BAPI-TIMESTAMP"]
            params["recv_window"] = headers["X-BAPI-RECV-WINDOW"]
            signature = self._generate_signature(params)
            headers["X-BAPI-SIGN"] = signature

        self._request_id += 1
        request_id = f"req_{self._request_id}"

        logger.debug(f"[{request_id}] {method} {url} params={params}")

        for attempt in range(retry_count):
            try:
                if method == "GET":
                    response = await self.session.get(
                        url, params=params, headers=headers
                    )
                elif method == "POST":
                    response = await self.session.post(
                        url, json=params, headers=headers
                    )
                elif method == "DELETE":
                    response = await self.session.delete(
                        url, params=params, headers=headers
                    )
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

                response_data = await response.json()

                if response.status == 200:
                    logger.debug(f"[{request_id}] Success: {response_data}")
                    return response_data
                else:
                    logger.error(
                        f"[{request_id}] Error {response.status}: "
                        f"{response_data}"
                    )
                    if attempt < retry_count - 1:
                        await asyncio.sleep(2 ** attempt)
                    else:
                        raise Exception(f"API error: {response_data}")

            except asyncio.TimeoutError:
                logger.error(
                    f"[{request_id}] Timeout on attempt {attempt + 1}"
                )
                if attempt < retry_count - 1:
                    await asyncio.sleep(2 ** attempt)
                else:
                    raise
            except Exception as e:
                logger.error(
                    f"[{request_id}] Error on attempt {attempt + 1}: {e}"
                )
                if attempt < retry_count - 1:
                    await asyncio.sleep(2 ** attempt)
                else:
                    raise

    def _get_mock_response(
        self, method: str, endpoint: str, params: Optional[Dict]
    ) -> Dict:
        """Get mock response for testing."""
        mock_responses = {
            "/v5/account/wallet-balance": {
                "retCode": 0,
                "retMsg": "OK",
                "result": {
                    "list": [{
                        "accountType": "UNIFIED",
                        "totalEquity": "10000.50",
                        "totalWalletBalance": "10000.50",
                        "coin": [{
                            "coin": "USDT",
                            "equity": "10000.50",
                            "walletBalance": "10000.50",
                            "availableToWithdraw": "9000.00"
                        }]
                    }]
                }
            },
            "/v5/order/create": {
                "retCode": 0,
                "retMsg": "OK",
                "result": {
                    "orderId": "mock_order_" + str(int(time.time())),
                    "orderLinkId": params.get("orderLinkId", "")
                }
            },
            "/v5/order/cancel": {
                "retCode": 0,
                "retMsg": "OK",
                "result": {
                    "orderId": params.get("orderId", "mock_order"),
                    "orderLinkId": params.get("orderLinkId", "")
                }
            },
            "/v5/order/realtime": {
                "retCode": 0,
                "retMsg": "OK",
                "result": {
                    "list": [{
                        "orderId": params.get("orderId", "mock_order"),
                        "orderStatus": "Filled",
                        "avgPrice": "40000",
                        "cumExecQty": "0.01",
                        "cumExecFee": "0.04"
                    }]
                }
            }
        }

        for pattern, response in mock_responses.items():
            if pattern in endpoint:
                logger.info(f"[MOCK] Returning mock response for {endpoint}")
                return response

        return {"retCode": 0, "retMsg": "OK", "result": {}}

    @rate_limit(calls=10, period=1)
    async def get_balance(
        self, account_type: str = "UNIFIED"
    ) -> Dict[str, Any]:
        """Get account balance."""
        params = {"accountType": account_type}
        response = await self._make_request(
            "GET",
            "/v5/account/wallet-balance",
            params=params
        )

        if response["retCode"] != 0:
            raise Exception(f"Failed to get balance: {response['retMsg']}")

        return response["result"]

    @rate_limit(calls=5, period=1)
    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        qty: Union[str, float],
        price: Optional[Union[str, float]] = None,
        time_in_force: str = "GTC",
        order_link_id: Optional[str] = None,
        reduce_only: bool = False,
        close_on_trigger: bool = False
    ) -> Dict[str, Any]:
        """Place a new order."""
        params = {
            "category": "spot",
            "symbol": symbol,
            "side": side.capitalize(),
            "orderType": order_type.capitalize(),
            "qty": str(qty),
            "timeInForce": time_in_force
        }

        if price and order_type.upper() == "LIMIT":
            params["price"] = str(price)

        if order_link_id:
            params["orderLinkId"] = order_link_id

        if reduce_only:
            params["reduceOnly"] = reduce_only

        if close_on_trigger:
            params["closeOnTrigger"] = close_on_trigger

        response = await self._make_request(
            "POST",
            "/v5/order/create",
            params=params
        )

        if response["retCode"] != 0:
            raise Exception(f"Failed to place order: {response['retMsg']}")

        logger.info(f"Order placed successfully: {response['result']}")
        return response["result"]

    @rate_limit(calls=5, period=1)
    async def cancel_order(
        self,
        symbol: str,
        order_id: Optional[str] = None,
        order_link_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Cancel an order."""
        params = {
            "category": "spot",
            "symbol": symbol
        }

        if order_id:
            params["orderId"] = order_id
        elif order_link_id:
            params["orderLinkId"] = order_link_id
        else:
            raise ValueError(
                "Either order_id or order_link_id must be provided"
            )

        response = await self._make_request(
            "POST",
            "/v5/order/cancel",
            params=params
        )

        if response["retCode"] != 0:
            raise Exception(f"Failed to cancel order: {response['retMsg']}")

        logger.info(f"Order cancelled successfully: {response['result']}")
        return response["result"]

    @rate_limit(calls=10, period=1)
    async def get_order_status(
        self,
        symbol: str,
        order_id: Optional[str] = None,
        order_link_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get order status."""
        params = {
            "category": "spot",
            "symbol": symbol
        }

        if order_id:
            params["orderId"] = order_id
        elif order_link_id:
            params["orderLinkId"] = order_link_id

        response = await self._make_request(
            "GET",
            "/v5/order/realtime",
            params=params
        )

        if response["retCode"] != 0:
            raise Exception(
                f"Failed to get order status: {response['retMsg']}"
            )

        orders = response["result"]["list"]
        if orders:
            return orders[0]
        else:
            return None

    @rate_limit(calls=10, period=1)
    async def get_kline(
        self,
        symbol: str,
        interval: str,
        limit: int = 200
    ) -> List[Dict[str, Any]]:
        """Get kline/candlestick data."""
        params = {
            "category": "spot",
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }

        response = await self._make_request(
            "GET",
            "/v5/market/kline",
            params=params,
            signed=False
        )

        if response["retCode"] != 0:
            raise Exception(f"Failed to get kline data: {response['retMsg']}")

        return response["result"]["list"]

    @rate_limit(calls=10, period=1)
    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Get ticker information."""
        params = {
            "category": "spot",
            "symbol": symbol
        }

        response = await self._make_request(
            "GET",
            "/v5/market/tickers",
            params=params,
            signed=False
        )

        if response["retCode"] != 0:
            raise Exception(f"Failed to get ticker: {response['retMsg']}")

        tickers = response["result"]["list"]
        if tickers:
            return tickers[0]
        else:
            return None

    async def get_server_time(self) -> int:
        """Get server time."""
        response = await self._make_request(
            "GET",
            "/v5/market/time",
            signed=False
        )

        if response["retCode"] != 0:
            raise Exception(f"Failed to get server time: {response['retMsg']}")

        return int(response["result"]["timeSecond"])

    async def test_connection(self) -> bool:
        """Test connection to Bybit API."""
        try:
            await self.get_server_time()
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
