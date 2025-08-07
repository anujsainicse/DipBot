"""
Integration tests for API contract compliance and WebSocket connections
"""

import asyncio
import json
import pytest
from typing import Any, Dict
import websockets

import httpx
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.bot import Bot, BotStatus
from app.models.bot_strategy import BotStrategy
from app.core.security import create_access_token, get_password_hash


class TestAuthenticationFlow:
    """Test authentication flow and token management."""

    @pytest.mark.asyncio
    async def test_register_login_flow(self, client: httpx.AsyncClient):
        """Test complete registration and login flow."""
        # Register new user
        register_data = {
            "email": "test@example.com",
            "username": "testuser",
            "password": "SecurePass123!"
        }

        response = await client.post(
            "/api/v1/auth/register", json=register_data
        )
        assert response.status_code == status.HTTP_201_CREATED
        user_data = response.json()
        assert user_data["email"] == register_data["email"]
        assert user_data["username"] == register_data["username"]
        assert "id" in user_data
        assert "password" not in user_data

        # Login with registered user
        login_data = {
            "email": register_data["email"],
            "password": register_data["password"]
        }

        response = await client.post("/api/v1/auth/login", json=login_data)
        assert response.status_code == status.HTTP_200_OK

        token_data = response.json()
        assert "access_token" in token_data
        assert "refresh_token" in token_data
        assert token_data["token_type"] == "bearer"
        assert "user" in token_data

        # Use access token to get user info
        headers = {"Authorization": f"Bearer {token_data['access_token']}"}
        response = await client.get("/api/v1/users/me", headers=headers)
        assert response.status_code == status.HTTP_200_OK

        me_data = response.json()
        assert me_data["email"] == register_data["email"]
        assert me_data["username"] == register_data["username"]

    @pytest.mark.asyncio
    async def test_token_refresh(
        self, client: httpx.AsyncClient, test_user: User
    ):
        """Test token refresh flow."""
        # Get initial tokens
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": test_user.email, "password": "testpass123"}
        )
        tokens = login_response.json()

        # Refresh token
        refresh_response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]}
        )
        assert refresh_response.status_code == status.HTTP_200_OK

        new_tokens = refresh_response.json()
        assert new_tokens["access_token"] != tokens["access_token"]
        assert "refresh_token" in new_tokens

        # Use new access token
        headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
        response = await client.get("/api/v1/users/me", headers=headers)
        assert response.status_code == status.HTTP_200_OK

    @pytest.mark.asyncio
    async def test_invalid_credentials(self, client: httpx.AsyncClient):
        """Test login with invalid credentials."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrong@example.com", "password": "wrongpass"}
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "INVALID_CREDENTIALS" in response.json()["code"]

    @pytest.mark.asyncio
    async def test_logout(
        self, client: httpx.AsyncClient, auth_headers: Dict[str, str]
    ):
        """Test logout flow."""
        response = await client.post(
            "/api/v1/auth/logout", headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        # Token should be revoked
        response = await client.get("/api/v1/users/me", headers=auth_headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestBotManagement:
    """Test bot CRUD operations and control."""

    @pytest.mark.asyncio
    async def test_create_bot(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str],
        test_strategy: BotStrategy,
        test_api_key_id: str
    ):
        """Test bot creation."""
        bot_data = {
            "name": "Test Bot",
            "symbol": "BTCUSDT",
            "strategy_id": str(test_strategy.id),
            "api_key_id": test_api_key_id,
            "max_position_size": 1000.0,
            "is_paper_trading": True
        }

        response = await client.post(
            "/api/v1/bots",
            json=bot_data,
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_201_CREATED

        created_bot = response.json()
        assert created_bot["name"] == bot_data["name"]
        assert created_bot["symbol"] == bot_data["symbol"]
        assert created_bot["status"] == "inactive"
        assert "id" in created_bot

    @pytest.mark.asyncio
    async def test_list_bots(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str],
        test_bots: list
    ):
        """Test listing bots with pagination."""
        response = await client.get(
            "/api/v1/bots?page=1&limit=10",
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert data["page"] == 1
        assert len(data["items"]) <= 10

    @pytest.mark.asyncio
    async def test_bot_control(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str],
        test_bot: Bot
    ):
        """Test bot control actions."""
        bot_id = str(test_bot.id)

        # Start bot
        response = await client.post(
            f"/api/v1/bots/{bot_id}/control",
            json={"action": "start"},
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "running"

        # Pause bot
        response = await client.post(
            f"/api/v1/bots/{bot_id}/control",
            json={"action": "pause"},
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "paused"

        # Resume bot
        response = await client.post(
            f"/api/v1/bots/{bot_id}/control",
            json={"action": "resume"},
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "running"

        # Stop bot
        response = await client.post(
            f"/api/v1/bots/{bot_id}/control",
            json={"action": "stop"},
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "inactive"

    @pytest.mark.asyncio
    async def test_bot_trades(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str],
        test_bot_with_trades: Bot
    ):
        """Test fetching bot trades."""
        bot_id = str(test_bot_with_trades.id)

        response = await client.get(
            f"/api/v1/bots/{bot_id}/trades",
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "items" in data
        assert len(data["items"]) > 0

        # Verify trade structure
        trade = data["items"][0]
        assert "id" in trade
        assert "bot_id" in trade
        assert "symbol" in trade
        assert "trade_type" in trade
        assert "status" in trade
        assert "entry_price" in trade


class TestMarketData:
    """Test market data endpoints."""

    @pytest.mark.asyncio
    async def test_get_ticker(self, client: httpx.AsyncClient):
        """Test market ticker endpoint."""
        response = await client.get("/api/v1/market/ticker/BTCUSDT")
        assert response.status_code == status.HTTP_200_OK

        ticker = response.json()
        assert ticker["symbol"] == "BTCUSDT"
        assert "last_price" in ticker
        assert "bid_price" in ticker
        assert "ask_price" in ticker
        assert "volume_24h" in ticker
        assert "timestamp" in ticker

    @pytest.mark.asyncio
    async def test_get_kline(self, client: httpx.AsyncClient):
        """Test kline data endpoint."""
        response = await client.get(
            "/api/v1/market/kline/BTCUSDT?interval=1h&limit=100"
        )
        assert response.status_code == status.HTTP_200_OK

        klines = response.json()
        assert isinstance(klines, list)
        assert len(klines) <= 100

        if klines:
            kline = klines[0]
            assert "timestamp" in kline
            assert "open" in kline
            assert "high" in kline
            assert "low" in kline
            assert "close" in kline
            assert "volume" in kline

    @pytest.mark.asyncio
    async def test_market_analysis(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str]
    ):
        """Test market analysis endpoint."""
        response = await client.get(
            "/api/v1/market/analysis/BTCUSDT",
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        analysis = response.json()
        assert analysis["symbol"] == "BTCUSDT"
        assert "current_price" in analysis
        assert "analysis" in analysis
        assert "recommendation" in analysis
        assert "confidence" in analysis

        # Verify analysis structure
        assert "trend" in analysis["analysis"]
        assert "support_levels" in analysis["analysis"]
        assert "resistance_levels" in analysis["analysis"]
        assert "indicators" in analysis["analysis"]


class TestWebSocketConnection:
    """Test WebSocket connections and real-time events."""

    @pytest.mark.asyncio
    async def test_websocket_connection(self, websocket_url: str):
        """Test basic WebSocket connection."""
        async with websockets.connect(websocket_url) as ws:
            # Send ping
            await ws.send(json.dumps({"type": "ping"}))

            # Receive pong
            response = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(response)
            assert data.get("type") == "pong"

    @pytest.mark.asyncio
    async def test_websocket_authentication(
        self,
        websocket_url: str,
        test_user: User
    ):
        """Test WebSocket authentication."""
        token = create_access_token(subject=str(test_user.id))

        async with websockets.connect(websocket_url) as ws:
            # Send authentication
            await ws.send(json.dumps({
                "type": "auth",
                "token": token
            }))

            # Receive auth confirmation
            response = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(response)
            assert data.get("type") == "auth_success"
            assert data.get("user_id") == str(test_user.id)

    @pytest.mark.asyncio
    async def test_websocket_subscription(
        self,
        websocket_url: str,
        test_user: User
    ):
        """Test WebSocket channel subscription."""
        token = create_access_token(subject=str(test_user.id))

        async with websockets.connect(websocket_url) as ws:
            # Authenticate
            await ws.send(json.dumps({
                "type": "auth",
                "token": token
            }))
            await ws.recv()  # Auth confirmation

            # Subscribe to ticker
            await ws.send(json.dumps({
                "action": "subscribe",
                "channels": ["ticker:BTCUSDT"]
            }))

            # Receive subscription confirmation
            response = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(response)
            assert data.get("type") == "subscribed"
            assert "ticker:BTCUSDT" in data.get("channels", [])

            # Should receive ticker updates
            response = await asyncio.wait_for(ws.recv(), timeout=10)
            data = json.loads(response)
            assert data.get("event") == "ticker"
            assert data.get("data", {}).get("symbol") == "BTCUSDT"

    @pytest.mark.asyncio
    async def test_websocket_trade_events(
        self,
        websocket_url: str,
        test_user: User,
        test_bot: Bot
    ):
        """Test receiving trade execution events."""
        token = create_access_token(subject=str(test_user.id))
        bot_id = str(test_bot.id)

        async with websockets.connect(websocket_url) as ws:
            # Authenticate and subscribe
            await ws.send(json.dumps({
                "type": "auth",
                "token": token
            }))
            await ws.recv()

            await ws.send(json.dumps({
                "action": "subscribe",
                "channels": [f"trades:{bot_id}"]
            }))
            await ws.recv()

            # Simulate trade execution
            # In real test, this would trigger a trade

            # Should receive trade event
            response = await asyncio.wait_for(ws.recv(), timeout=10)
            data = json.loads(response)
            assert data.get("event") == "trade_executed"
            assert data.get("data", {}).get("bot_id") == bot_id


class TestErrorHandling:
    """Test error handling and validation."""

    @pytest.mark.asyncio
    async def test_validation_errors(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str]
    ):
        """Test request validation errors."""
        # Invalid bot creation (missing required fields)
        response = await client.post(
            "/api/v1/bots",
            json={"name": "Test Bot"},  # Missing required fields
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        error_data = response.json()
        assert "detail" in error_data
        assert isinstance(error_data["detail"], list)
        assert any(
            "field required" in str(err).lower()
            for err in error_data["detail"]
        )

    @pytest.mark.asyncio
    async def test_not_found_errors(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str]
    ):
        """Test 404 errors for non-existent resources."""
        fake_id = "550e8400-e29b-41d4-a716-446655440000"

        response = await client.get(
            f"/api/v1/bots/{fake_id}",
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

        error_data = response.json()
        assert "code" in error_data
        assert error_data["code"] == "NOT_FOUND"

    @pytest.mark.asyncio
    async def test_unauthorized_access(self, client: httpx.AsyncClient):
        """Test unauthorized access to protected endpoints."""
        response = await client.get("/api/v1/users/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

        response = await client.get("/api/v1/bots")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

        response = await client.post("/api/v1/bots", json={})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_rate_limiting(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str]
    ):
        """Test API rate limiting."""
        # Make many requests quickly
        responses = []
        for _ in range(50):
            response = await client.get(
                "/api/v1/market/ticker/BTCUSDT",
                headers=auth_headers
            )
            responses.append(response)

        # Should get rate limited eventually
        rate_limited = any(r.status_code == 429 for r in responses)
        assert rate_limited, "Rate limiting not triggered"

        # Check rate limit headers
        for response in responses:
            if response.status_code == 429:
                assert "X-RateLimit-Limit" in response.headers
                assert "X-RateLimit-Remaining" in response.headers
                assert "X-RateLimit-Reset" in response.headers


class TestHealthEndpoints:
    """Test health check endpoints."""

    @pytest.mark.asyncio
    async def test_basic_health_check(self, client: httpx.AsyncClient):
        """Test basic health endpoint."""
        response = await client.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK

        health = response.json()
        assert health["status"] == "healthy"
        assert "timestamp" in health
        assert "service" in health
        assert "version" in health

    @pytest.mark.asyncio
    async def test_detailed_health_check(self, client: httpx.AsyncClient):
        """Test detailed health check."""
        response = await client.get("/api/v1/health/detailed")
        assert response.status_code == status.HTTP_200_OK

        health = response.json()
        assert "status" in health
        assert "checks" in health
        assert "uptime_seconds" in health

        # Verify component checks
        checks = health["checks"]
        assert "database" in checks
        assert "redis" in checks
        assert "bybit_api" in checks
        assert "system" in checks

        # Each check should have status
        for component, check in checks.items():
            assert "status" in check

    @pytest.mark.asyncio
    async def test_readiness_probe(self, client: httpx.AsyncClient):
        """Test Kubernetes readiness probe."""
        response = await client.get("/api/v1/health/ready")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] in ["ready", "not_ready"]

    @pytest.mark.asyncio
    async def test_liveness_probe(self, client: httpx.AsyncClient):
        """Test Kubernetes liveness probe."""
        response = await client.get("/api/v1/health/live")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] == "alive"
        assert "timestamp" in data


class TestContractCompliance:
    """Test OpenAPI contract compliance."""

    @pytest.mark.asyncio
    async def test_response_schemas(
        self,
        client: httpx.AsyncClient,
        auth_headers: Dict[str, str]
    ):
        """Test that responses match OpenAPI schemas."""
        # Test user schema
        response = await client.get("/api/v1/users/me", headers=auth_headers)
        user = response.json()
        self._validate_user_schema(user)

        # Test bot schema
        response = await client.get("/api/v1/bots", headers=auth_headers)
        bots = response.json()
        if bots["items"]:
            self._validate_bot_schema(bots["items"][0])

        # Test trade schema
        response = await client.get("/api/v1/trades", headers=auth_headers)
        trades = response.json()
        if trades["items"]:
            self._validate_trade_schema(trades["items"][0])

    def _validate_user_schema(self, user: Dict[str, Any]):
        """Validate user object against schema."""
        required_fields = [
            "id", "email", "username", "is_active", "created_at"
        ]
        for field in required_fields:
            assert field in user, f"Missing required field: {field}"

        # Validate field types
        assert isinstance(user["id"], str)
        assert isinstance(user["email"], str)
        assert isinstance(user["username"], str)
        assert isinstance(user["is_active"], bool)

    def _validate_bot_schema(self, bot: Dict[str, Any]):
        """Validate bot object against schema."""
        required_fields = [
            "id", "name", "symbol", "status", "strategy_id",
            "max_position_size", "created_at"
        ]
        for field in required_fields:
            assert field in bot, f"Missing required field: {field}"

        # Validate status enum
        valid_statuses = ["inactive", "running", "paused", "error"]
        assert bot["status"] in valid_statuses

    def _validate_trade_schema(self, trade: Dict[str, Any]):
        """Validate trade object against schema."""
        required_fields = [
            "id", "bot_id", "symbol", "trade_type", "status",
            "entry_price", "quantity", "created_at"
        ]
        for field in required_fields:
            assert field in trade, f"Missing required field: {field}"

        # Validate enums
        assert trade["trade_type"] in ["buy", "sell"]
        assert trade["status"] in [
            "pending", "filled", "partial", "cancelled", "failed"
        ]


# Fixtures for testing
@pytest.fixture
async def test_user(db: AsyncSession) -> User:
    """Create a test user."""
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash=get_password_hash("testpass123"),
        is_active=True,
        is_verified=True
    )
    db.add(user)
    await db.commit()
    return user


@pytest.fixture
async def test_strategy(db: AsyncSession, test_user: User) -> BotStrategy:
    """Create a test strategy."""
    strategy = BotStrategy(
        user_id=test_user.id,
        name="Test Strategy",
        strategy_type="dip_buying",
        config={
            "dip_threshold": -5.0,
            "recovery_target": 2.0,
            "stop_loss": -10.0
        },
        is_active=True
    )
    db.add(strategy)
    await db.commit()
    return strategy


@pytest.fixture
async def test_bot(
    db: AsyncSession,
    test_user: User,
    test_strategy: BotStrategy
) -> Bot:
    """Create a test bot."""
    bot = Bot(
        user_id=test_user.id,
        name="Test Bot",
        symbol="BTCUSDT",
        strategy_id=test_strategy.id,
        status=BotStatus.INACTIVE,
        max_position_size=1000.0,
        is_paper_trading=True
    )
    db.add(bot)
    await db.commit()
    return bot


@pytest.fixture
def auth_headers(test_user: User) -> Dict[str, str]:
    """Create auth headers with test user token."""
    token = create_access_token(subject=str(test_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def websocket_url() -> str:
    """WebSocket URL for testing."""
    return "ws://localhost:8000/ws"
