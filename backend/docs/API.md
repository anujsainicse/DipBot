# DipBot API Documentation

## Overview

The DipBot API is a RESTful service for cryptocurrency trading bot management. It provides endpoints for user management, bot configuration, trade execution, and market analysis.

- **Base URL**: `https://api.dipbot.io/v1`
- **API Version**: 1.0.0
- **Protocol**: HTTPS
- **Data Format**: JSON

## Authentication

### Overview
DipBot uses JWT (JSON Web Tokens) for authentication with a two-token system:
- **Access Token**: Short-lived token for API requests (30 minutes default)
- **Refresh Token**: Long-lived token for obtaining new access tokens (7 days default)

### Authentication Flow

```mermaid
sequenceDiagram
    participant Client
    participant API
    
    Client->>API: POST /auth/login
    API-->>Client: Access Token + Refresh Token
    
    Client->>API: GET /users/me (Authorization: Bearer <token>)
    API-->>Client: User Data
    
    Note over Client,API: When access token expires
    Client->>API: POST /auth/refresh
    API-->>Client: New Access Token
```

### Login

**POST** `/auth/login`

```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "user@example.com",
    "username": "johndoe",
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

### Register

**POST** `/auth/register`

```json
{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "SecurePass123!"
}
```

### Refresh Token

**POST** `/auth/refresh`

```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### Logout

**POST** `/auth/logout`
```
Authorization: Bearer <access_token>
```

## Using Authentication

All protected endpoints require the `Authorization` header:

```
Authorization: Bearer <access_token>
```

Example cURL request:
```bash
curl -H "Authorization: Bearer <access_token>" \
     https://api.dipbot.io/v1/users/me
```

## User Management

### Get Current User

**GET** `/users/me`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200 OK):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "username": "johndoe",
  "is_active": true,
  "is_verified": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

### Update User Profile

**PATCH** `/users/me`

```json
{
  "username": "newusername",
  "notification_settings": {
    "email_notifications": true,
    "push_notifications": false,
    "trade_alerts": true
  }
}
```

### API Key Management

#### List API Keys

**GET** `/users/api-keys`

**Response (200 OK):**
```json
[
  {
    "id": "750e8400-e29b-41d4-a716-446655440001",
    "name": "Bybit Testnet",
    "exchange": "bybit",
    "is_testnet": true,
    "created_at": "2024-01-10T08:00:00Z",
    "last_used_at": "2024-01-15T14:30:00Z"
  }
]
```

#### Create API Key

**POST** `/users/api-keys`

```json
{
  "name": "My Bybit Key",
  "exchange": "bybit",
  "api_key": "your-api-key",
  "api_secret": "your-api-secret",
  "is_testnet": true
}
```

#### Delete API Key

**DELETE** `/users/api-keys/{id}`

**Response (204 No Content)**

## Bot Management

### List Bots

**GET** `/bots`

**Query Parameters:**
- `status` (optional): Filter by bot status (`inactive`, `running`, `paused`, `error`)
- `page` (optional): Page number (default: 1)
- `limit` (optional): Items per page (default: 20, max: 100)

**Example Request:**
```
GET /bots?status=running&page=1&limit=10
```

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": "850e8400-e29b-41d4-a716-446655440001",
      "name": "BTC Dip Buyer",
      "symbol": "BTCUSDT",
      "status": "running",
      "strategy_id": "650e8400-e29b-41d4-a716-446655440001",
      "api_key_id": "750e8400-e29b-41d4-a716-446655440001",
      "is_paper_trading": true,
      "max_position_size": 1000.0,
      "current_position": 0.025,
      "total_trades": 42,
      "successful_trades": 28,
      "total_profit_loss": 234.56,
      "last_trade_at": "2024-01-15T13:45:00Z",
      "created_at": "2024-01-08T10:00:00Z",
      "updated_at": "2024-01-15T14:00:00Z",
      "strategy": {
        "id": "650e8400-e29b-41d4-a716-446655440001",
        "name": "Conservative Dip Buyer",
        "strategy_type": "dip_buying"
      }
    }
  ],
  "total": 5,
  "page": 1,
  "limit": 10,
  "pages": 1
}
```

### Create Bot

**POST** `/bots`

```json
{
  "name": "ETH Scalper",
  "symbol": "ETHUSDT",
  "strategy_id": "650e8400-e29b-41d4-a716-446655440002",
  "api_key_id": "750e8400-e29b-41d4-a716-446655440001",
  "max_position_size": 500.0,
  "is_paper_trading": true
}
```

**Response (201 Created):**
```json
{
  "id": "850e8400-e29b-41d4-a716-446655440002",
  "name": "ETH Scalper",
  "symbol": "ETHUSDT",
  "status": "inactive",
  "strategy_id": "650e8400-e29b-41d4-a716-446655440002",
  "api_key_id": "750e8400-e29b-41d4-a716-446655440001",
  "is_paper_trading": true,
  "max_position_size": 500.0,
  "current_position": 0,
  "total_trades": 0,
  "successful_trades": 0,
  "total_profit_loss": 0,
  "last_trade_at": null,
  "created_at": "2024-01-15T15:00:00Z",
  "updated_at": "2024-01-15T15:00:00Z"
}
```

### Get Bot Details

**GET** `/bots/{id}`

**Response (200 OK):**
```json
{
  "id": "850e8400-e29b-41d4-a716-446655440001",
  "name": "BTC Dip Buyer",
  "symbol": "BTCUSDT",
  "status": "running",
  "strategy": {
    "id": "650e8400-e29b-41d4-a716-446655440001",
    "name": "Conservative Dip Buyer",
    "description": "Buys on moderate dips with tight risk management",
    "strategy_type": "dip_buying",
    "config": {
      "dip_threshold": -5.0,
      "recovery_target": 2.0,
      "stop_loss": -3.0,
      "take_profit": 10.0
    }
  },
  "performance": {
    "total_trades": 42,
    "successful_trades": 28,
    "win_rate": 66.67,
    "total_profit_loss": 234.56,
    "avg_profit": 15.30,
    "max_drawdown": -45.20
  }
}
```

### Update Bot

**PATCH** `/bots/{id}`

```json
{
  "name": "Updated Bot Name",
  "max_position_size": 1500.0,
  "is_paper_trading": false
}
```

### Control Bot

**POST** `/bots/{id}/control`

```json
{
  "action": "start"  // "start", "stop", "pause", "resume"
}
```

**Response (200 OK):**
```json
{
  "id": "850e8400-e29b-41d4-a716-446655440001",
  "status": "running",
  "updated_at": "2024-01-15T15:30:00Z"
}
```

### Get Bot Trades

**GET** `/bots/{id}/trades`

**Query Parameters:**
- `page` (optional): Page number
- `limit` (optional): Items per page

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": "950e8400-e29b-41d4-a716-446655440001",
      "bot_id": "850e8400-e29b-41d4-a716-446655440001",
      "order_id": "ORDER_12345",
      "symbol": "BTCUSDT",
      "trade_type": "buy",
      "status": "filled",
      "entry_price": 43500.0,
      "exit_price": 44200.0,
      "quantity": 0.01,
      "fees": 0.50,
      "profit_loss": 7.00,
      "profit_loss_percentage": 1.61,
      "executed_at": "2024-01-13T10:15:00Z",
      "created_at": "2024-01-13T10:15:00Z"
    }
  ],
  "total": 42,
  "page": 1,
  "limit": 20,
  "pages": 3
}
```

### Delete Bot

**DELETE** `/bots/{id}`

**Response (204 No Content)**

## Strategy Management

### List Strategies

**GET** `/strategies`

**Response (200 OK):**
```json
[
  {
    "id": "650e8400-e29b-41d4-a716-446655440001",
    "name": "Conservative Dip Buyer",
    "description": "Buys on moderate dips with tight risk management",
    "strategy_type": "dip_buying",
    "config": {
      "dip_threshold": -5.0,
      "recovery_target": 2.0,
      "stop_loss": -3.0,
      "take_profit": 10.0,
      "time_window": "1h",
      "indicators": {
        "rsi": {"enabled": true, "period": 14, "oversold": 30}
      }
    },
    "is_active": true,
    "created_at": "2024-01-05T09:00:00Z"
  }
]
```

### Create Strategy

**POST** `/strategies`

```json
{
  "name": "Aggressive Scalper",
  "description": "Quick trades on small price movements",
  "strategy_type": "scalping",
  "config": {
    "entry_threshold": -2.0,
    "exit_threshold": 1.5,
    "stop_loss": -1.0,
    "time_limit_minutes": 30,
    "max_trades_per_day": 10
  }
}
```

### Update Strategy

**PATCH** `/strategies/{id}`

### Delete Strategy

**DELETE** `/strategies/{id}`

## Trade Management

### List All Trades

**GET** `/trades`

**Query Parameters:**
- `symbol` (optional): Filter by trading symbol
- `status` (optional): Filter by trade status
- `start_date` (optional): Start date filter (ISO 8601)
- `end_date` (optional): End date filter (ISO 8601)
- `page`, `limit`: Pagination

**Example:**
```
GET /trades?symbol=BTCUSDT&status=filled&start_date=2024-01-01T00:00:00Z
```

### Get Trade Details

**GET** `/trades/{id}`

**Response (200 OK):**
```json
{
  "id": "950e8400-e29b-41d4-a716-446655440001",
  "bot_id": "850e8400-e29b-41d4-a716-446655440001",
  "order_id": "ORDER_12345",
  "symbol": "BTCUSDT",
  "trade_type": "buy",
  "status": "filled",
  "entry_price": 43500.0,
  "exit_price": 44200.0,
  "quantity": 0.01,
  "fees": 0.50,
  "profit_loss": 7.00,
  "profit_loss_percentage": 1.61,
  "executed_at": "2024-01-13T10:15:00Z",
  "created_at": "2024-01-13T10:15:00Z",
  "bot": {
    "id": "850e8400-e29b-41d4-a716-446655440001",
    "name": "BTC Dip Buyer"
  }
}
```

## Market Data

### Get Market Ticker

**GET** `/market/ticker/{symbol}`

**Example:** `GET /market/ticker/BTCUSDT`

**Response (200 OK):**
```json
{
  "symbol": "BTCUSDT",
  "last_price": 45123.45,
  "bid_price": 45120.00,
  "ask_price": 45125.00,
  "volume_24h": 1234567.89,
  "price_change_24h": 567.89,
  "price_change_percentage_24h": 1.28,
  "high_24h": 45500.00,
  "low_24h": 44000.00,
  "timestamp": "2024-01-15T15:45:00Z"
}
```

### Get Kline Data

**GET** `/market/kline/{symbol}`

**Query Parameters:**
- `interval` (required): Kline interval (`1m`, `5m`, `15m`, `30m`, `1h`, `4h`, `1d`)
- `limit` (optional): Number of klines (default: 200, max: 1000)

**Example:** `GET /market/kline/BTCUSDT?interval=1h&limit=100`

**Response (200 OK):**
```json
[
  {
    "timestamp": "2024-01-15T15:00:00Z",
    "open": 45000.0,
    "high": 45200.0,
    "low": 44800.0,
    "close": 45100.0,
    "volume": 123.45
  }
]
```

### Get Market Analysis

**GET** `/market/analysis/{symbol}`

**Response (200 OK):**
```json
{
  "symbol": "BTCUSDT",
  "current_price": 45123.45,
  "analysis": {
    "trend": "bullish",
    "support_levels": [44000, 43500, 43000],
    "resistance_levels": [46000, 46500, 47000],
    "indicators": {
      "rsi": 65.4,
      "macd": {
        "value": 123.45,
        "signal": 98.76,
        "histogram": 24.69
      },
      "moving_averages": {
        "sma_20": 44800.0,
        "sma_50": 44500.0,
        "ema_20": 44900.0
      }
    }
  },
  "recommendation": "buy",
  "confidence": 75.5
}
```

### Get Dip Events

**GET** `/market/dips`

**Query Parameters:**
- `symbol` (optional): Filter by symbol
- `min_percentage` (optional): Minimum dip percentage
- `start_date` (optional): Start date filter

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": "a50e8400-e29b-41d4-a716-446655440001",
      "symbol": "BTCUSDT",
      "detected_at": "2024-01-12T14:30:00Z",
      "price_at_detection": 42000.0,
      "dip_percentage": -5.5,
      "recovery_price": 43500.0,
      "recovery_time": "2024-01-13T10:15:00Z",
      "triggered_bots": 3,
      "metadata": {
        "rsi": 28,
        "volume_spike": 2.3,
        "market_sentiment": "fear"
      }
    }
  ],
  "total": 15,
  "page": 1,
  "limit": 20,
  "pages": 1
}
```

## Health & Monitoring

### Basic Health Check

**GET** `/health`

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T15:50:00Z",
  "service": "DipBot API",
  "version": "1.0.0"
}
```

### Detailed Health Check

**GET** `/health/detailed`

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T15:50:00Z",
  "service": "DipBot API",
  "version": "1.0.0",
  "uptime_seconds": 86400,
  "uptime_human": "1d 0h 0m",
  "checks": {
    "database": {
      "status": "healthy",
      "latency_ms": 2.5,
      "database_size_mb": 124.3,
      "active_connections": 5
    },
    "redis": {
      "status": "healthy",
      "latency_ms": 0.8,
      "connected_clients": 3,
      "used_memory": "12.4MB"
    },
    "bybit_api": {
      "status": "healthy",
      "latency_ms": 45.2,
      "time_sync_diff_seconds": 0.2
    }
  }
}
```

### Readiness Probe

**GET** `/health/ready`

**Response (200 OK):**
```json
{
  "status": "ready",
  "timestamp": "2024-01-15T15:50:00Z"
}
```

### Liveness Probe

**GET** `/health/live`

**Response (200 OK):**
```json
{
  "status": "alive",
  "timestamp": "2024-01-15T15:50:00Z"
}
```

## WebSocket Events

### Connection

**URL:** `wss://api.dipbot.io/ws`

**Authentication:**
```json
{
  "type": "auth",
  "token": "your-access-token"
}
```

**Response:**
```json
{
  "type": "auth_success",
  "user_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### Subscriptions

**Subscribe to Channels:**
```json
{
  "action": "subscribe",
  "channels": [
    "ticker:BTCUSDT",
    "trades:850e8400-e29b-41d4-a716-446655440001",
    "dips:BTCUSDT"
  ]
}
```

**Subscription Confirmation:**
```json
{
  "type": "subscribed",
  "channels": ["ticker:BTCUSDT", "trades:850e8400-e29b-41d4-a716-446655440001"]
}
```

### Event Types

#### Ticker Updates
```json
{
  "event": "ticker",
  "data": {
    "symbol": "BTCUSDT",
    "last_price": 45123.45,
    "bid_price": 45120.00,
    "ask_price": 45125.00,
    "volume_24h": 1234567.89,
    "timestamp": "2024-01-15T15:55:00Z"
  },
  "timestamp": "2024-01-15T15:55:00Z"
}
```

#### Trade Executed
```json
{
  "event": "trade_executed",
  "data": {
    "id": "950e8400-e29b-41d4-a716-446655440001",
    "bot_id": "850e8400-e29b-41d4-a716-446655440001",
    "symbol": "BTCUSDT",
    "trade_type": "buy",
    "status": "filled",
    "entry_price": 43500.0,
    "quantity": 0.01,
    "executed_at": "2024-01-15T15:55:00Z"
  },
  "timestamp": "2024-01-15T15:55:00Z"
}
```

#### Bot Status Change
```json
{
  "event": "bot_status_changed",
  "data": {
    "bot_id": "850e8400-e29b-41d4-a716-446655440001",
    "old_status": "inactive",
    "new_status": "running",
    "timestamp": "2024-01-15T15:55:00Z"
  },
  "timestamp": "2024-01-15T15:55:00Z"
}
```

#### Dip Detected
```json
{
  "event": "dip_detected",
  "data": {
    "id": "a50e8400-e29b-41d4-a716-446655440001",
    "symbol": "BTCUSDT",
    "detected_at": "2024-01-15T15:55:00Z",
    "price_at_detection": 42000.0,
    "dip_percentage": -5.5,
    "metadata": {
      "rsi": 28,
      "volume_spike": 2.3
    }
  },
  "timestamp": "2024-01-15T15:55:00Z"
}
```

### Unsubscribe
```json
{
  "action": "unsubscribe",
  "channels": ["ticker:BTCUSDT"]
}
```

### Keep-Alive
```json
{
  "type": "ping"
}
```

**Response:**
```json
{
  "type": "pong"
}
```

## Error Codes

### HTTP Status Codes

- **200 OK**: Request successful
- **201 Created**: Resource created successfully
- **204 No Content**: Request successful, no response body
- **400 Bad Request**: Invalid request parameters
- **401 Unauthorized**: Authentication required or invalid
- **403 Forbidden**: Access denied
- **404 Not Found**: Resource not found
- **409 Conflict**: Resource already exists
- **422 Unprocessable Entity**: Validation error
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server error

### Error Response Format

```json
{
  "code": "VALIDATION_ERROR",
  "message": "Invalid request parameters",
  "details": {
    "field": "email",
    "issue": "Invalid email format"
  }
}
```

### Common Error Codes

| Code | Description |
|------|-------------|
| `INVALID_CREDENTIALS` | Invalid login credentials |
| `TOKEN_EXPIRED` | Access token has expired |
| `TOKEN_INVALID` | Access token is invalid |
| `VALIDATION_ERROR` | Request validation failed |
| `RESOURCE_NOT_FOUND` | Requested resource not found |
| `PERMISSION_DENIED` | Insufficient permissions |
| `RATE_LIMIT_EXCEEDED` | API rate limit exceeded |
| `BOT_ALREADY_RUNNING` | Bot is already in running state |
| `INSUFFICIENT_BALANCE` | Insufficient account balance |
| `EXCHANGE_ERROR` | Error from exchange API |
| `STRATEGY_NOT_FOUND` | Trading strategy not found |
| `API_KEY_INVALID` | Exchange API key is invalid |

### Validation Errors

```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "field required",
      "type": "value_error.missing"
    },
    {
      "loc": ["body", "password"],
      "msg": "ensure this value has at least 8 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

## Rate Limits

### Default Limits

| Endpoint Category | Requests per Minute | Requests per Hour |
|------------------|---------------------|-------------------|
| Authentication | 10 | 100 |
| User Management | 60 | 1000 |
| Bot Management | 120 | 2000 |
| Market Data | 300 | 5000 |
| Trading Operations | 60 | 1000 |
| WebSocket Connections | 10 | 50 |

### Rate Limit Headers

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1642248300
X-RateLimit-RetryAfter: 15
```

### Rate Limit Response

```json
{
  "code": "RATE_LIMIT_EXCEEDED",
  "message": "API rate limit exceeded",
  "details": {
    "limit": 60,
    "remaining": 0,
    "reset_time": "2024-01-15T16:00:00Z",
    "retry_after": 15
  }
}
```

## SDK Examples

### Python
```python
import requests
import websocket
import json

class DipBotAPI:
    def __init__(self, base_url="https://api.dipbot.io/v1"):
        self.base_url = base_url
        self.access_token = None
        
    def login(self, email, password):
        response = requests.post(f"{self.base_url}/auth/login", json={
            "email": email,
            "password": password
        })
        data = response.json()
        self.access_token = data["access_token"]
        return data
        
    def get_headers(self):
        return {"Authorization": f"Bearer {self.access_token}"}
        
    def get_bots(self):
        response = requests.get(
            f"{self.base_url}/bots", 
            headers=self.get_headers()
        )
        return response.json()
        
    def create_bot(self, bot_data):
        response = requests.post(
            f"{self.base_url}/bots",
            json=bot_data,
            headers=self.get_headers()
        )
        return response.json()

# Usage
api = DipBotAPI()
api.login("user@example.com", "password")
bots = api.get_bots()
```

### JavaScript/Node.js
```javascript
class DipBotAPI {
    constructor(baseUrl = 'https://api.dipbot.io/v1') {
        this.baseUrl = baseUrl;
        this.accessToken = null;
    }
    
    async login(email, password) {
        const response = await fetch(`${this.baseUrl}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password }),
        });
        
        const data = await response.json();
        this.accessToken = data.access_token;
        return data;
    }
    
    getHeaders() {
        return {
            'Authorization': `Bearer ${this.accessToken}`,
            'Content-Type': 'application/json',
        };
    }
    
    async getBots() {
        const response = await fetch(`${this.baseUrl}/bots`, {
            headers: this.getHeaders(),
        });
        return response.json();
    }
    
    // WebSocket connection
    connectWebSocket() {
        const ws = new WebSocket('wss://api.dipbot.io/ws');
        
        ws.onopen = () => {
            ws.send(JSON.stringify({
                type: 'auth',
                token: this.accessToken
            }));
        };
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('WebSocket message:', data);
        };
        
        return ws;
    }
}

// Usage
const api = new DipBotAPI();
await api.login('user@example.com', 'password');
const bots = await api.getBots();
const ws = api.connectWebSocket();
```

### cURL Examples

**Login:**
```bash
curl -X POST https://api.dipbot.io/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!"
  }'
```

**Get Bots:**
```bash
curl -X GET https://api.dipbot.io/v1/bots \
  -H "Authorization: Bearer <access_token>"
```

**Create Bot:**
```bash
curl -X POST https://api.dipbot.io/v1/bots \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Trading Bot",
    "symbol": "BTCUSDT",
    "strategy_id": "650e8400-e29b-41d4-a716-446655440001",
    "api_key_id": "750e8400-e29b-41d4-a716-446655440001",
    "max_position_size": 1000.0,
    "is_paper_trading": true
  }'
```

## API Versioning

The API uses URL versioning. The current version is `v1`. Future versions will be released as `v2`, `v3`, etc.

- Current: `https://api.dipbot.io/v1/`
- Future: `https://api.dipbot.io/v2/`

### Version Compatibility

- **v1**: Current stable version
- Deprecated versions will be supported for 6 months after a new version release
- Breaking changes will result in a new API version

## Support

- **Documentation**: [docs.dipbot.io](https://docs.dipbot.io)
- **Support Email**: support@dipbot.io
- **Status Page**: [status.dipbot.io](https://status.dipbot.io)
- **GitHub Issues**: [github.com/dipbot/api/issues](https://github.com/dipbot/api/issues)