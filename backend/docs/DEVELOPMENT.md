# DipBot Backend Development Guide

## Table of Contents

1. [Getting Started](#getting-started)
2. [Development Environment](#development-environment)
3. [Project Structure](#project-structure)
4. [Development Workflow](#development-workflow)
5. [Testing Guide](#testing-guide)
6. [Debugging](#debugging)
7. [Database Operations](#database-operations)
8. [API Development](#api-development)
9. [Background Tasks](#background-tasks)
10. [Common Issues](#common-issues)
11. [Best Practices](#best-practices)

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Poetry (for local development)
- Git
- Make (optional, for convenience commands)

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-org/dipbot.git
   cd dipbot
   ```

2. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **First-time setup:**
   ```bash
   make dev-setup
   ```

4. **Start development environment:**
   ```bash
   make dev
   ```

5. **Verify installation:**
   ```bash
   curl http://localhost:8000/api/v1/health
   ```

## Development Environment

### Using Docker (Recommended)

The easiest way to get started is using Docker Compose:

```bash
# Start all services
make dev

# View logs
make logs-backend

# Enter backend container shell
make shell-backend

# Stop services
make stop
```

### Local Development Setup

For local development without Docker:

1. **Install Poetry:**
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. **Install dependencies:**
   ```bash
   cd backend
   poetry install
   ```

3. **Activate virtual environment:**
   ```bash
   poetry shell
   ```

4. **Set up database:**
   ```bash
   # Start PostgreSQL and Redis
   docker-compose up -d postgres redis
   
   # Run migrations
   alembic upgrade head
   ```

5. **Start development server:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Environment Variables

Key environment variables for development:

```bash
# Application
ENV=development
DEBUG=true
SECRET_KEY=your-dev-secret-key

# Database
DATABASE_URL=postgresql+asyncpg://dipbot_user:dipbot_pass@localhost:5432/dipbot

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=dipbot_redis_pass

# Bybit API (get from https://testnet.bybit.com/)
BYBIT_API_KEY=your-testnet-api-key
BYBIT_API_SECRET=your-testnet-api-secret
BYBIT_TESTNET=true

# Debugging
DEBUGPY_ENABLE=true
DEBUGPY_PORT=5678
```

## Project Structure

```
backend/
├── app/                        # Main application code
│   ├── api/                    # API layer
│   │   ├── v1/                 # API version 1
│   │   │   ├── endpoints/      # API endpoints
│   │   │   └── dependencies.py # Route dependencies
│   │   └── dependencies.py     # Global dependencies
│   ├── core/                   # Core functionality
│   │   ├── config.py          # Configuration
│   │   ├── database.py        # Database connection
│   │   ├── security.py        # Authentication/security
│   │   └── redis.py           # Redis connection
│   ├── models/                # Database models
│   │   ├── base.py           # Base model classes
│   │   ├── user.py           # User model
│   │   ├── bot.py            # Bot model
│   │   └── ...               # Other models
│   ├── services/              # Business logic services
│   │   ├── bybit/            # Bybit exchange integration
│   │   ├── auth/             # Authentication service
│   │   ├── bot/              # Bot management service
│   │   └── ...               # Other services
│   ├── schemas/              # Pydantic schemas
│   │   ├── user.py           # User schemas
│   │   ├── bot.py            # Bot schemas
│   │   └── ...               # Other schemas
│   ├── utils/                # Utility functions
│   └── main.py               # FastAPI application entry point
├── alembic/                  # Database migrations
│   ├── versions/             # Migration files
│   ├── env.py               # Alembic configuration
│   └── script.py.mako       # Migration template
├── tests/                    # Test files
│   ├── unit/                # Unit tests
│   ├── integration/         # Integration tests
│   ├── fixtures/            # Test fixtures
│   └── conftest.py          # Test configuration
├── scripts/                  # Utility scripts
├── docs/                     # Documentation
├── Dockerfile               # Production Docker image
├── Dockerfile.dev           # Development Docker image
├── pyproject.toml           # Poetry configuration
└── alembic.ini             # Alembic configuration
```

### Code Organization Principles

1. **Separation of Concerns**: Each module has a single responsibility
2. **Layered Architecture**: API → Services → Models → Database
3. **Dependency Injection**: Use FastAPI's dependency system
4. **Type Hints**: All functions should have type annotations
5. **Async/Await**: Use async patterns throughout

## Development Workflow

### 1. Feature Development

```bash
# Create feature branch
git checkout -b feature/new-trading-strategy

# Make changes
# ... code ...

# Run tests
make test-backend

# Check code quality
make lint-backend
make format-backend

# Commit changes
git add .
git commit -m "feat: add new trading strategy"

# Push and create PR
git push origin feature/new-trading-strategy
```

### 2. Database Changes

```bash
# Create migration
alembic revision --autogenerate -m "add new table"

# Review generated migration
# Edit alembic/versions/xxx_add_new_table.py if needed

# Apply migration
alembic upgrade head

# Test rollback
alembic downgrade -1
alembic upgrade head
```

### 3. Adding New Endpoints

1. **Create Pydantic schemas** (app/schemas/):
   ```python
   from pydantic import BaseModel
   from typing import Optional
   from uuid import UUID

   class BotCreate(BaseModel):
       name: str
       symbol: str
       strategy_id: UUID
       max_position_size: float

   class BotResponse(BaseModel):
       id: UUID
       name: str
       symbol: str
       status: str
       # ... other fields
   ```

2. **Create service layer** (app/services/):
   ```python
   from sqlalchemy.ext.asyncio import AsyncSession
   from app.models.bot import Bot
   from app.schemas.bot import BotCreate

   class BotService:
       def __init__(self, db: AsyncSession):
           self.db = db

       async def create_bot(self, user_id: UUID, bot_data: BotCreate) -> Bot:
           bot = Bot(**bot_data.dict(), user_id=user_id)
           self.db.add(bot)
           await self.db.commit()
           await self.db.refresh(bot)
           return bot
   ```

3. **Create API endpoint** (app/api/v1/endpoints/):
   ```python
   from fastapi import APIRouter, Depends
   from app.services.bot import BotService
   from app.api.dependencies import get_current_user, get_db

   router = APIRouter()

   @router.post("/bots", response_model=BotResponse)
   async def create_bot(
       bot_data: BotCreate,
       current_user: User = Depends(get_current_user),
       db: AsyncSession = Depends(get_db)
   ):
       service = BotService(db)
       bot = await service.create_bot(current_user.id, bot_data)
       return bot
   ```

4. **Add to router** (app/api/v1/api.py):
   ```python
   from app.api.v1.endpoints import bots
   
   api_router.include_router(bots.router, prefix="/bots", tags=["bots"])
   ```

### 4. Adding Background Tasks

```python
from fastapi import BackgroundTasks

@router.post("/bots/{bot_id}/start")
async def start_bot(
    bot_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    # Start bot logic
    background_tasks.add_task(monitor_bot_performance, bot_id)
    return {"message": "Bot started"}

async def monitor_bot_performance(bot_id: UUID):
    # Background task logic
    pass
```

## Testing Guide

### Running Tests

```bash
# All tests
make test-backend

# Unit tests only
pytest tests/unit/ -v

# Integration tests
pytest tests/integration/ -v

# With coverage
pytest --cov=app --cov-report=html

# Watch mode
pytest-watch

# Specific test
pytest tests/unit/test_auth.py::test_login_success -v
```

### Test Structure

#### Unit Tests
```python
import pytest
from unittest.mock import AsyncMock
from app.services.auth import AuthService
from app.core.security import verify_password

@pytest.mark.asyncio
async def test_login_success():
    # Arrange
    mock_db = AsyncMock()
    auth_service = AuthService(mock_db)
    
    # Act
    result = await auth_service.login("test@example.com", "password")
    
    # Assert
    assert result.access_token is not None
    assert result.user.email == "test@example.com"

def test_password_verification():
    # Test synchronous code
    hashed = get_password_hash("password")
    assert verify_password("password", hashed) is True
```

#### Integration Tests
```python
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_create_bot_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Login first
        login_response = await client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "password"
        })
        token = login_response.json()["access_token"]
        
        # Create bot
        response = await client.post(
            "/bots",
            json={
                "name": "Test Bot",
                "symbol": "BTCUSDT",
                "strategy_id": "550e8400-e29b-41d4-a716-446655440000",
                "max_position_size": 1000.0
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 201
        assert response.json()["name"] == "Test Bot"
```

### Test Fixtures

Create reusable fixtures in `tests/conftest.py`:

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import get_password_hash

@pytest.fixture
async def test_user(db: AsyncSession) -> User:
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash=get_password_hash("password")
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

@pytest.fixture
def auth_headers(test_user: User) -> dict:
    token = create_access_token(subject=str(test_user.id))
    return {"Authorization": f"Bearer {token}"}
```

### Mocking External Services

```python
from unittest.mock import patch, AsyncMock

@patch('app.services.bybit.client.BybitClient')
@pytest.mark.asyncio
async def test_bot_with_mocked_exchange(mock_bybit):
    # Setup mock
    mock_client = AsyncMock()
    mock_client.get_balance.return_value = {"USDT": {"free": 1000.0}}
    mock_bybit.return_value = mock_client
    
    # Test code that uses Bybit client
    service = BotService(db)
    result = await service.check_balance(user_id)
    
    assert result["USDT"]["free"] == 1000.0
    mock_client.get_balance.assert_called_once()
```

## Debugging

### VS Code Debugging

1. **Set up launch.json** (already configured):
   ```json
   {
     "name": "Python: Remote Attach (Backend)",
     "type": "python",
     "request": "attach",
     "connect": {
       "host": "localhost",
       "port": 5678
     }
   }
   ```

2. **Start debugging mode:**
   ```bash
   # Set environment variable
   export DEBUGPY_ENABLE=true
   
   # Start with Docker
   make dev
   
   # Or locally
   python -m debugpy --listen 0.0.0.0:5678 --wait-for-client -m uvicorn app.main:app --reload
   ```

3. **Attach debugger in VS Code** (F5)

### Logging

Configure logging levels:

```python
import logging
from loguru import logger

# In development
logger.add("logs/app.log", rotation="10 MB", level="DEBUG")

# Use structured logging
logger.info("User logged in", user_id=user.id, email=user.email)
logger.error("Database error", error=str(e), query="SELECT * FROM users")
```

### Database Debugging

```bash
# Connect to database
make shell-db

# View query logs
# In postgresql.conf: log_statement = 'all'

# Check slow queries
SELECT query, total_time, calls, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

### Performance Debugging

```python
import time
from functools import wraps

def timing_decorator(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.time()
        result = await func(*args, **kwargs)
        end = time.time()
        logger.info(f"{func.__name__} took {end - start:.2f}s")
        return result
    return wrapper

@timing_decorator
async def slow_operation():
    # Your code here
    pass
```

## Database Operations

### Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1

# Show history
alembic history

# Show current version
alembic current
```

### Manual Migration

```python
"""Add new column to users table

Revision ID: abc123
Create Date: 2024-01-15
"""

from alembic import op
import sqlalchemy as sa

def upgrade():
    op.add_column('users', 
        sa.Column('phone_number', sa.String(20), nullable=True))

def downgrade():
    op.drop_column('users', 'phone_number')
```

### Database Queries

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

# Basic query
async def get_user_by_email(db: AsyncSession, email: str) -> User:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()

# Query with relationships
async def get_user_with_bots(db: AsyncSession, user_id: UUID) -> User:
    result = await db.execute(
        select(User)
        .options(selectinload(User.bots))
        .where(User.id == user_id)
    )
    return result.scalar_one_or_none()

# Complex query
async def get_profitable_bots(db: AsyncSession) -> List[Bot]:
    result = await db.execute(
        select(Bot)
        .where(Bot.total_profit_loss > 0)
        .order_by(Bot.total_profit_loss.desc())
        .limit(10)
    )
    return result.scalars().all()
```

### Transactions

```python
async def transfer_funds(db: AsyncSession, from_bot: Bot, to_bot: Bot, amount: float):
    async with db.begin():
        # Both operations succeed or both fail
        from_bot.balance -= amount
        to_bot.balance += amount
        
        await db.flush()  # Execute SQL but don't commit
        
        if from_bot.balance < 0:
            raise ValueError("Insufficient funds")
        
        # Commit happens automatically
```

## API Development

### Request/Response Models

```python
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from uuid import UUID

class BotCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    symbol: str = Field(..., regex=r'^[A-Z]{6,}$')
    strategy_id: UUID
    max_position_size: float = Field(..., gt=0)
    
    @validator('symbol')
    def validate_symbol(cls, v):
        if not v.endswith('USDT'):
            raise ValueError('Symbol must end with USDT')
        return v

class BotResponse(BaseModel):
    id: UUID
    name: str
    symbol: str
    status: str
    created_at: datetime
    
    class Config:
        orm_mode = True  # For SQLAlchemy models
```

### Error Handling

```python
from fastapi import HTTPException, status
from app.core.exceptions import DipBotException

class BotNotFound(DipBotException):
    pass

@router.get("/bots/{bot_id}")
async def get_bot(bot_id: UUID, db: AsyncSession = Depends(get_db)):
    bot = await get_bot_by_id(db, bot_id)
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found"
        )
    return bot

# Global exception handler
@app.exception_handler(BotNotFound)
async def bot_not_found_handler(request: Request, exc: BotNotFound):
    return JSONResponse(
        status_code=404,
        content={"code": "BOT_NOT_FOUND", "message": str(exc)}
    )
```

### Dependency Injection

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

async def get_bot_service(db: AsyncSession = Depends(get_db)) -> BotService:
    return BotService(db)

async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@router.post("/bots")
async def create_bot(
    bot_data: BotCreate,
    service: BotService = Depends(get_bot_service),
    current_user: User = Depends(get_current_active_user)
):
    return await service.create_bot(current_user.id, bot_data)
```

### WebSocket Handling

```python
from fastapi import WebSocket, WebSocketDisconnect
from app.core.websocket import ConnectionManager

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message["type"] == "subscribe":
                await manager.subscribe(websocket, message["channels"])
            elif message["type"] == "ping":
                await websocket.send_text('{"type": "pong"}')
                
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
```

## Background Tasks

### Celery Setup

```python
from celery import Celery

celery_app = Celery(
    "dipbot",
    broker="redis://localhost:6379/1",
    backend="redis://localhost:6379/2",
    include=["app.tasks"]
)

# Task definition
@celery_app.task
def process_market_data(symbol: str):
    # Long-running task
    pass

# Usage in API
@router.post("/analyze/{symbol}")
async def analyze_symbol(symbol: str):
    task = process_market_data.delay(symbol)
    return {"task_id": task.id}
```

### FastAPI Background Tasks

```python
from fastapi import BackgroundTasks

@router.post("/bots/{bot_id}/start")
async def start_bot(
    bot_id: UUID,
    background_tasks: BackgroundTasks
):
    # Quick response
    background_tasks.add_task(initialize_bot, bot_id)
    return {"message": "Bot starting..."}

async def initialize_bot(bot_id: UUID):
    # Runs in background
    await setup_trading_connection(bot_id)
    await load_strategy_parameters(bot_id)
```

## Common Issues

### Database Connection Issues

**Problem**: `sqlalchemy.exc.DisconnectionError`

**Solution**:
```python
# Add connection pooling
DATABASE_URL = "postgresql+asyncpg://user:pass@host:5432/db?pool_size=10&max_overflow=20"

# Handle disconnections
from sqlalchemy.exc import DisconnectionError

async def robust_query(db: AsyncSession):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            result = await db.execute(query)
            return result
        except DisconnectionError:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(1)
```

### Memory Leaks

**Problem**: High memory usage in production

**Solution**:
```python
# Close database sessions properly
@app.middleware("http")
async def db_session_middleware(request: Request, call_next):
    try:
        response = await call_next(request)
        return response
    finally:
        # Ensure session is closed
        await db.close()

# Use async context managers
async def get_data():
    async with get_db_session() as db:
        # Use db
        pass
    # Session automatically closed
```

### Rate Limiting Issues

**Problem**: Hitting exchange API limits

**Solution**:
```python
import asyncio
from collections import defaultdict

class RateLimiter:
    def __init__(self):
        self.calls = defaultdict(list)
    
    async def acquire(self, key: str, limit: int, period: int):
        now = time.time()
        self.calls[key] = [
            call_time for call_time in self.calls[key]
            if now - call_time < period
        ]
        
        if len(self.calls[key]) >= limit:
            sleep_time = period - (now - self.calls[key][0])
            await asyncio.sleep(sleep_time)
        
        self.calls[key].append(now)

# Usage
rate_limiter = RateLimiter()

async def api_call():
    await rate_limiter.acquire("bybit", 10, 60)  # 10 calls per minute
    # Make API call
```

### Testing Database Issues

**Problem**: Tests interfering with each other

**Solution**:
```python
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

@pytest.fixture(scope="function")
async def db_session():
    # Create test database
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSession(engine) as session:
        yield session
    
    await engine.dispose()
```

### Docker Development Issues

**Problem**: Hot reload not working

**Solution**:
```yaml
# docker-compose.yml
volumes:
  - ./backend:/app  # Remove :ro flag
  - backend-cache:/app/.cache  # Separate cache volume

environment:
  - WATCHPACK_POLLING=true
  - CHOKIDAR_USEPOLLING=true
```

## Best Practices

### Code Quality

1. **Type Hints**: Always use type hints
   ```python
   from typing import Optional, List, Dict
   from uuid import UUID

   async def get_user_bots(user_id: UUID) -> List[Bot]:
       # Implementation
       pass
   ```

2. **Error Handling**: Use specific exceptions
   ```python
   class BotServiceException(Exception):
       pass

   class BotNotFound(BotServiceException):
       pass

   class BotAlreadyRunning(BotServiceException):
       pass
   ```

3. **Logging**: Use structured logging
   ```python
   logger.info("Bot created", user_id=user_id, bot_id=bot.id, symbol=bot.symbol)
   ```

4. **Documentation**: Write docstrings
   ```python
   async def create_bot(self, user_id: UUID, bot_data: BotCreate) -> Bot:
       """
       Create a new trading bot for a user.
       
       Args:
           user_id: The ID of the user creating the bot
           bot_data: Bot configuration data
           
       Returns:
           The created bot instance
           
       Raises:
           StrategyNotFound: If the specified strategy doesn't exist
           InsufficientPermissions: If user can't create bots
       """
   ```

### Performance

1. **Database Queries**: Use eager loading
   ```python
   # Good
   users = await db.execute(
       select(User).options(selectinload(User.bots))
   )
   
   # Bad - N+1 queries
   users = await db.execute(select(User))
   for user in users:
       bots = await db.execute(select(Bot).where(Bot.user_id == user.id))
   ```

2. **Caching**: Cache expensive operations
   ```python
   from app.core.cache import cache

   @cache(expire=300)  # 5 minutes
   async def get_market_analysis(symbol: str) -> MarketAnalysis:
       # Expensive calculation
       pass
   ```

3. **Async/Await**: Don't block the event loop
   ```python
   # Good
   import aiohttp

   async def fetch_data(url: str):
       async with aiohttp.ClientSession() as session:
           async with session.get(url) as response:
               return await response.json()

   # Bad
   import requests

   async def fetch_data(url: str):
       return requests.get(url).json()  # Blocks event loop
   ```

### Security

1. **Input Validation**: Validate all inputs
   ```python
   from pydantic import BaseModel, validator

   class BotCreate(BaseModel):
       name: str
       symbol: str
       
       @validator('symbol')
       def validate_symbol(cls, v):
           if not re.match(r'^[A-Z0-9]+$', v):
               raise ValueError('Invalid symbol format')
           return v
   ```

2. **SQL Injection Prevention**: Use parameterized queries
   ```python
   # Good
   result = await db.execute(
       select(User).where(User.email == email)
   )
   
   # Bad
   query = f"SELECT * FROM users WHERE email = '{email}'"
   ```

3. **Secrets Management**: Don't hardcode secrets
   ```python
   from app.core.config import settings
   
   # Good
   api_key = settings.BYBIT_API_KEY
   
   # Bad
   api_key = "hardcoded-key-123"
   ```

### Testing

1. **Test Coverage**: Aim for >80% coverage
   ```bash
   pytest --cov=app --cov-report=html --cov-fail-under=80
   ```

2. **Test Isolation**: Each test should be independent
   ```python
   @pytest.fixture(autouse=True)
   async def clean_database():
       # Clean up before each test
       yield
       # Clean up after each test
   ```

3. **Mock External Services**: Don't hit real APIs in tests
   ```python
   @patch('app.services.bybit.client.BybitClient')
   async def test_bot_creation(mock_client):
       # Test with mocked client
       pass
   ```

This development guide provides a comprehensive overview of backend development practices for DipBot. Follow these guidelines to maintain code quality, performance, and reliability.