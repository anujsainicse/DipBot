"""Redis connection pool and utilities."""
import asyncio
import json
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Union

import redis.asyncio as redis
from loguru import logger

from app.core.config import settings


class RedisManager:
    """Redis connection pool manager with utilities."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: int = 0,
        password: Optional[str] = None,
        max_connections: int = 50,
        decode_responses: bool = False
    ):
        """Initialize Redis manager."""
        self.host = host or settings.REDIS_HOST
        self.port = port or settings.REDIS_PORT
        self.db = db
        self.password = password or settings.REDIS_PASSWORD
        self.max_connections = max_connections
        self.decode_responses = decode_responses

        self.pool: Optional[redis.ConnectionPool] = None
        self.client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self._pubsub_task: Optional[asyncio.Task] = None
        self._subscribers: Dict[str, List[Callable]] = {}

        logger.info(
            f"Initialized RedisManager (host={self.host}, port={self.port})"
        )

    async def connect(self):
        """Create Redis connection pool and client."""
        if not self.pool:
            self.pool = redis.ConnectionPool(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password,
                max_connections=self.max_connections,
                decode_responses=self.decode_responses
            )

        self.client = redis.Redis(connection_pool=self.pool)

        # Test connection
        await self.client.ping()
        logger.info("Redis connection established")

    async def disconnect(self):
        """Close Redis connections."""
        if self._pubsub_task and not self._pubsub_task.done():
            self._pubsub_task.cancel()
            try:
                await self._pubsub_task
            except asyncio.CancelledError:
                pass

        if self.pubsub:
            await self.pubsub.close()

        if self.client:
            await self.client.close()

        if self.pool:
            await self.pool.disconnect()

        logger.info("Redis connections closed")

    async def initialize(self):
        """Initialize Redis connection - alias for connect."""
        await self.connect()

    async def close(self):
        """Close Redis connections - alias for disconnect."""
        await self.disconnect()

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.disconnect()

    # Cache operations
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        value = await self.client.get(key)
        if value:
            try:
                return (
                    json.loads(value) if isinstance(value, bytes) else value
                )
            except (json.JSONDecodeError, TypeError):
                return value
        return None

    async def set(
        self,
        key: str,
        value: Any,
        expire: Optional[int] = None
    ) -> bool:
        """Set value in cache with optional expiration."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        elif not isinstance(value, (str, bytes)):
            value = str(value)

        result = await self.client.set(key, value, ex=expire)
        return bool(result)

    async def delete(self, key: Union[str, List[str]]) -> int:
        """Delete key(s) from cache."""
        if isinstance(key, str):
            key = [key]
        return await self.client.delete(*key)

    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        return bool(await self.client.exists(key))

    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for a key."""
        return bool(await self.client.expire(key, seconds))

    async def ttl(self, key: str) -> int:
        """Get time to live for a key."""
        return await self.client.ttl(key)

    # Hash operations
    async def hget(self, name: str, key: str) -> Optional[Any]:
        """Get value from hash."""
        value = await self.client.hget(name, key)
        if value:
            try:
                return (
                    json.loads(value) if isinstance(value, bytes) else value
                )
            except (json.JSONDecodeError, TypeError):
                return value
        return None

    async def hset(self, name: str, key: str, value: Any) -> int:
        """Set value in hash."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        elif not isinstance(value, (str, bytes)):
            value = str(value)
        return await self.client.hset(name, key, value)

    async def hgetall(self, name: str) -> Dict[str, Any]:
        """Get all values from hash."""
        data = await self.client.hgetall(name)
        result = {}
        for key, value in data.items():
            try:
                result[key] = (
                    json.loads(value) if isinstance(value, bytes) else value
                )
            except (json.JSONDecodeError, TypeError):
                result[key] = value
        return result

    # List operations
    async def lpush(self, key: str, value: Any) -> int:
        """Push value to the left of list."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        return await self.client.lpush(key, value)

    async def rpush(self, key: str, value: Any) -> int:
        """Push value to the right of list."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        return await self.client.rpush(key, value)

    async def lrange(self, key: str, start: int, end: int) -> List[Any]:
        """Get range of values from list."""
        values = await self.client.lrange(key, start, end)
        result = []
        for value in values:
            try:
                result.append(
                    json.loads(value) if isinstance(value, bytes) else value
                )
            except (json.JSONDecodeError, TypeError):
                result.append(value)
        return result

    # Time series operations for price data
    async def add_price_data(
        self,
        symbol: str,
        price: float,
        volume: float,
        timestamp: Optional[datetime] = None
    ) -> bool:
        """Add price data point to time series."""
        if not timestamp:
            timestamp = datetime.utcnow()

        key = f"price:{symbol}"
        score = timestamp.timestamp()
        value = json.dumps({
            "price": price,
            "volume": volume,
            "timestamp": timestamp.isoformat()
        })

        await self.client.zadd(key, {value: score})

        # Keep only last 24 hours of data
        cutoff = (datetime.utcnow() - timedelta(hours=24)).timestamp()
        await self.client.zremrangebyscore(key, 0, cutoff)

        return True

    async def get_price_data(
        self,
        symbol: str,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get price data from time series."""
        key = f"price:{symbol}"

        if not start:
            start = datetime.utcnow() - timedelta(hours=1)
        if not end:
            end = datetime.utcnow()

        start_score = start.timestamp()
        end_score = end.timestamp()

        data = await self.client.zrangebyscore(
            key,
            start_score,
            end_score,
            start=0,
            num=limit
        )

        result = []
        for item in data:
            try:
                result.append(json.loads(item))
            except json.JSONDecodeError:
                pass

        return result

    # Pub/Sub operations
    async def subscribe(self, channel: str, handler: Callable):
        """Subscribe to a channel."""
        if not self.pubsub:
            self.pubsub = self.client.pubsub()
            self._pubsub_task = asyncio.create_task(self._pubsub_reader())

        await self.pubsub.subscribe(channel)

        if channel not in self._subscribers:
            self._subscribers[channel] = []
        self._subscribers[channel].append(handler)

        logger.info(f"Subscribed to channel: {channel}")

    async def unsubscribe(self, channel: str):
        """Unsubscribe from a channel."""
        if self.pubsub:
            await self.pubsub.unsubscribe(channel)

        if channel in self._subscribers:
            del self._subscribers[channel]

        logger.info(f"Unsubscribed from channel: {channel}")

    async def publish(self, channel: str, message: Any) -> int:
        """Publish message to a channel."""
        if isinstance(message, (dict, list)):
            message = json.dumps(message)
        elif not isinstance(message, (str, bytes)):
            message = str(message)

        return await self.client.publish(channel, message)

    async def _pubsub_reader(self):
        """Read messages from pub/sub channels."""
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    channel = message["channel"]
                    if isinstance(channel, bytes):
                        channel = channel.decode()

                    data = message["data"]
                    if isinstance(data, bytes):
                        try:
                            data = json.loads(data)
                        except json.JSONDecodeError:
                            data = data.decode()

                    # Call handlers
                    handlers = self._subscribers.get(channel, [])
                    for handler in handlers:
                        try:
                            if asyncio.iscoroutinefunction(handler):
                                await handler(data)
                            else:
                                handler(data)
                        except Exception as e:
                            logger.error(
                                f"Error in pub/sub handler for {channel}: {e}"
                            )

        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error in pub/sub reader: {e}")

    # Session management
    async def create_session(
        self,
        session_id: str,
        data: Dict[str, Any],
        expire: int = 3600
    ) -> bool:
        """Create a session."""
        key = f"session:{session_id}"
        return await self.set(key, data, expire)

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data."""
        key = f"session:{session_id}"
        return await self.get(key)

    async def update_session(
        self,
        session_id: str,
        data: Dict[str, Any],
        expire: Optional[int] = None
    ) -> bool:
        """Update session data."""
        key = f"session:{session_id}"
        result = await self.set(key, data)
        if expire:
            await self.expire(key, expire)
        return result

    async def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        key = f"session:{session_id}"
        return bool(await self.delete(key))

    # Distributed locking
    async def acquire_lock(
        self,
        resource: str,
        timeout: int = 10,
        blocking: bool = True,
        blocking_timeout: Optional[int] = None
    ) -> Optional["RedisLock"]:
        """Acquire a distributed lock."""
        lock = RedisLock(self.client, resource, timeout)
        acquired = await lock.acquire(blocking, blocking_timeout)
        return lock if acquired else None

    # Cache decorator
    def cache(
        self,
        key_prefix: str,
        expire: int = 300,
        key_func: Optional[Callable] = None
    ):
        """Cache decorator for async functions."""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = (
                        f"{key_prefix}:{key_func(*args, **kwargs)}"
                    )
                else:
                    cache_key = (
                        f"{key_prefix}:{str(args)}:{str(kwargs)}"
                    )

                # Try to get from cache
                cached = await self.get(cache_key)
                if cached is not None:
                    logger.debug(f"Cache hit for {cache_key}")
                    return cached

                # Call function and cache result
                result = await func(*args, **kwargs)
                await self.set(cache_key, result, expire)
                logger.debug(f"Cached result for {cache_key}")

                return result

            return wrapper
        return decorator

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        try:
            start = datetime.utcnow()
            await self.client.ping()
            latency = (
                (datetime.utcnow() - start).total_seconds() * 1000
            )

            info = await self.client.info()

            return {
                "status": "healthy",
                "latency_ms": round(latency, 2),
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "unknown"),
                "uptime_days": info.get("uptime_in_days", 0)
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


class RedisLock:
    """Distributed lock using Redis."""

    def __init__(self, client: redis.Redis, resource: str, timeout: int = 10):
        """Initialize lock."""
        self.client = client
        self.resource = resource
        self.timeout = timeout
        self.key = f"lock:{resource}"
        self.token = None

    async def acquire(
        self,
        blocking: bool = True,
        blocking_timeout: Optional[int] = None
    ) -> bool:
        """Acquire the lock."""
        import uuid
        self.token = str(uuid.uuid4())

        if blocking:
            start = datetime.utcnow()
            while True:
                acquired = await self.client.set(
                    self.key,
                    self.token,
                    nx=True,
                    ex=self.timeout
                )

                if acquired:
                    logger.debug(f"Lock acquired for {self.resource}")
                    return True

                if blocking_timeout:
                    elapsed = (
                        (datetime.utcnow() - start).total_seconds()
                    )
                    if elapsed >= blocking_timeout:
                        logger.warning(
                            f"Lock acquisition timeout for {self.resource}"
                        )
                        return False

                await asyncio.sleep(0.1)
        else:
            acquired = await self.client.set(
                self.key,
                self.token,
                nx=True,
                ex=self.timeout
            )

            if acquired:
                logger.debug(f"Lock acquired for {self.resource}")
            return bool(acquired)

    async def release(self) -> bool:
        """Release the lock."""
        if not self.token:
            return False

        # Use Lua script for atomic check and delete
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """

        result = await self.client.eval(lua_script, 1, self.key, self.token)

        if result:
            logger.debug(f"Lock released for {self.resource}")

        return bool(result)

    async def __aenter__(self):
        """Async context manager entry."""
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.release()


# Global Redis manager instance
redis_manager = RedisManager()

# Alias for backwards compatibility
redis_client = redis_manager
