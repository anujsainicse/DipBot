"""Bybit WebSocket connection manager."""
import asyncio
import json
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

import websockets
from loguru import logger


class ConnectionState(Enum):
    """WebSocket connection states."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    CLOSING = "closing"


class BybitWebSocketManager:
    """WebSocket connection manager with auto-reconnection."""

    def __init__(
        self,
        testnet: bool = False,
        max_connections: int = 5,
        ping_interval: int = 20,
        ping_timeout: int = 10,
        reconnect_interval: int = 5,
        max_reconnect_attempts: int = 10
    ):
        """Initialize WebSocket manager."""
        self.testnet = testnet
        self.max_connections = max_connections
        self.ping_interval = ping_interval
        self.ping_timeout = ping_timeout
        self.reconnect_interval = reconnect_interval
        self.max_reconnect_attempts = max_reconnect_attempts

        if testnet:
            self.ws_url = "wss://stream-testnet.bybit.com/v5/public/spot"
        else:
            self.ws_url = "wss://stream.bybit.com/v5/public/spot"

        # Connection management
        self.connections: Dict[str, websockets.WebSocketClientProtocol] = {}
        self.connection_states: Dict[str, ConnectionState] = {}
        self.reconnect_counts: Dict[str, int] = {}

        # Subscription management
        # connection_id -> set of channels
        self.subscriptions: Dict[str, Set[str]] = {}
        # channel -> list of handlers
        self.channel_handlers: Dict[str, List[Callable]] = {}

        # Event handlers
        self.event_handlers: Dict[str, List[Callable]] = {
            "connected": [],
            "disconnected": [],
            "reconnected": [],
            "error": [],
            "message": []
        }

        # Tasks
        self.tasks: Dict[str, asyncio.Task] = {}
        self.running = False

        logger.info(f"Initialized BybitWebSocketManager (testnet={testnet})")

    async def start(self):
        """Start the WebSocket manager."""
        self.running = True
        logger.info("Starting WebSocket manager")

    async def stop(self):
        """Stop the WebSocket manager and close all connections."""
        self.running = False
        logger.info("Stopping WebSocket manager")

        # Cancel all tasks
        for task_id, task in self.tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        # Close all connections
        for conn_id in list(self.connections.keys()):
            await self._close_connection(conn_id)

        logger.info("WebSocket manager stopped")

    def on(self, event: str, handler: Callable):
        """Register an event handler."""
        if event in self.event_handlers:
            self.event_handlers[event].append(handler)
            logger.debug(f"Registered handler for event: {event}")
        else:
            logger.warning(f"Unknown event type: {event}")

    def off(self, event: str, handler: Callable):
        """Unregister an event handler."""
        if (
            event in self.event_handlers
            and handler in self.event_handlers[event]
        ):
            self.event_handlers[event].remove(handler)
            logger.debug(f"Unregistered handler for event: {event}")

    async def _emit(self, event: str, *args, **kwargs):
        """Emit an event to all registered handlers."""
        handlers = self.event_handlers.get(event, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(*args, **kwargs)
                else:
                    handler(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error in event handler for {event}: {e}")

    async def subscribe(
        self,
        channels: List[str],
        handler: Optional[Callable] = None,
        connection_id: Optional[str] = None
    ) -> str:
        """Subscribe to channels."""
        if not self.running:
            await self.start()

        # Get or create connection
        if connection_id and connection_id in self.connections:
            conn_id = connection_id
        else:
            conn_id = await self._get_or_create_connection()

        # Add subscriptions
        if conn_id not in self.subscriptions:
            self.subscriptions[conn_id] = set()

        for channel in channels:
            self.subscriptions[conn_id].add(channel)

            # Register handler if provided
            if handler:
                if channel not in self.channel_handlers:
                    self.channel_handlers[channel] = []
                if handler not in self.channel_handlers[channel]:
                    self.channel_handlers[channel].append(handler)

        # Send subscription message
        await self._send_subscription(conn_id, channels, "subscribe")

        logger.info(
            f"Subscribed to channels: {channels} on connection {conn_id}"
        )
        return conn_id

    async def unsubscribe(
        self,
        channels: List[str],
        connection_id: Optional[str] = None
    ):
        """Unsubscribe from channels."""
        if connection_id:
            conn_ids = (
                [connection_id]
                if connection_id in self.connections
                else []
            )
        else:
            # Find connections with these subscriptions
            conn_ids = [
                conn_id for conn_id, subs in self.subscriptions.items()
                if any(channel in subs for channel in channels)
            ]

        for conn_id in conn_ids:
            # Remove subscriptions
            if conn_id in self.subscriptions:
                for channel in channels:
                    self.subscriptions[conn_id].discard(channel)

            # Send unsubscription message
            if conn_id in self.connections:
                await self._send_subscription(conn_id, channels, "unsubscribe")

        logger.info(f"Unsubscribed from channels: {channels}")

    async def _get_or_create_connection(self) -> str:
        """Get an existing connection or create a new one."""
        # Find connection with least subscriptions
        if self.connections:
            conn_id = min(
                self.connections.keys(),
                key=lambda x: len(self.subscriptions.get(x, set()))
            )
            if len(self.connections) < self.max_connections:
                # Create new connection if under limit
                conn_id = f"conn_{len(self.connections)}"
                await self._create_connection(conn_id)
            return conn_id
        else:
            # Create first connection
            conn_id = "conn_0"
            await self._create_connection(conn_id)
            return conn_id

    async def _create_connection(self, conn_id: str):
        """Create a new WebSocket connection."""
        if conn_id in self.connections:
            logger.warning(f"Connection {conn_id} already exists")
            return

        self.connection_states[conn_id] = ConnectionState.CONNECTING
        self.reconnect_counts[conn_id] = 0

        try:
            ws = await websockets.connect(
                self.ws_url,
                ping_interval=self.ping_interval,
                ping_timeout=self.ping_timeout
            )

            self.connections[conn_id] = ws
            self.connection_states[conn_id] = ConnectionState.CONNECTED

            # Start message handler task
            self.tasks[f"{conn_id}_handler"] = asyncio.create_task(
                self._handle_messages(conn_id)
            )

            # Start ping task
            self.tasks[f"{conn_id}_ping"] = asyncio.create_task(
                self._ping_task(conn_id)
            )

            await self._emit("connected", conn_id)
            logger.info(f"WebSocket connection {conn_id} established")

        except Exception as e:
            logger.error(f"Failed to create connection {conn_id}: {e}")
            self.connection_states[conn_id] = ConnectionState.DISCONNECTED
            await self._emit("error", conn_id, e)

            # Schedule reconnection
            if self.running:
                asyncio.create_task(self._reconnect(conn_id))

    async def _close_connection(self, conn_id: str):
        """Close a WebSocket connection."""
        if conn_id not in self.connections:
            return

        self.connection_states[conn_id] = ConnectionState.CLOSING

        # Cancel tasks
        for task_name in [f"{conn_id}_handler", f"{conn_id}_ping"]:
            if task_name in self.tasks:
                task = self.tasks[task_name]
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
                del self.tasks[task_name]

        # Close WebSocket
        ws = self.connections.get(conn_id)
        if ws:
            await ws.close()
            del self.connections[conn_id]

        # Clean up state
        self.connection_states[conn_id] = ConnectionState.DISCONNECTED
        if conn_id in self.subscriptions:
            del self.subscriptions[conn_id]
        if conn_id in self.reconnect_counts:
            del self.reconnect_counts[conn_id]

        await self._emit("disconnected", conn_id)
        logger.info(f"WebSocket connection {conn_id} closed")

    async def _reconnect(self, conn_id: str):
        """Reconnect a WebSocket connection."""
        if not self.running:
            return

        self.connection_states[conn_id] = ConnectionState.RECONNECTING
        attempt = self.reconnect_counts.get(conn_id, 0)

        if attempt >= self.max_reconnect_attempts:
            logger.error(f"Max reconnection attempts reached for {conn_id}")
            await self._close_connection(conn_id)
            return

        # Exponential backoff
        delay = min(
            self.reconnect_interval * (2 ** attempt), 60
        )
        logger.info(
            f"Reconnecting {conn_id} in {delay}s (attempt {attempt + 1})"
        )
        await asyncio.sleep(delay)

        self.reconnect_counts[conn_id] = attempt + 1

        # Store subscriptions to restore
        subs_to_restore = self.subscriptions.get(conn_id, set()).copy()

        # Close existing connection
        if conn_id in self.connections:
            ws = self.connections[conn_id]
            if not ws.closed:
                await ws.close()
            del self.connections[conn_id]

        # Create new connection
        await self._create_connection(conn_id)

        # Restore subscriptions
        if conn_id in self.connections and subs_to_restore:
            await self._send_subscription(
                conn_id, list(subs_to_restore), "subscribe"
            )
            self.subscriptions[conn_id] = subs_to_restore

        await self._emit("reconnected", conn_id)

    async def _handle_messages(self, conn_id: str):
        """Handle incoming messages from a WebSocket connection."""
        ws = self.connections.get(conn_id)
        if not ws:
            return

        try:
            async for message in ws:
                try:
                    data = json.loads(message)
                    await self._process_message(conn_id, data)
                except json.JSONDecodeError as e:
                    logger.error(
                        f"Failed to parse message from {conn_id}: {e}"
                    )
                except Exception as e:
                    logger.error(
                        f"Error processing message from {conn_id}: {e}"
                    )

        except websockets.exceptions.ConnectionClosed:
            logger.warning(f"Connection {conn_id} closed")
        except Exception as e:
            logger.error(f"Error in message handler for {conn_id}: {e}")
        finally:
            if self.running and conn_id in self.connections:
                asyncio.create_task(self._reconnect(conn_id))

    async def _process_message(self, conn_id: str, data: Dict[str, Any]):
        """Process a WebSocket message."""
        # Emit raw message event
        await self._emit("message", conn_id, data)

        # Handle different message types
        if "success" in data:
            # Subscription response
            logger.debug(f"Subscription response from {conn_id}: {data}")

        elif "topic" in data:
            # Market data message
            topic = data["topic"]

            # Call channel-specific handlers
            if topic in self.channel_handlers:
                for handler in self.channel_handlers[topic]:
                    try:
                        if asyncio.iscoroutinefunction(handler):
                            await handler(data)
                        else:
                            handler(data)
                    except Exception as e:
                        logger.error(
                            f"Error in channel handler for {topic}: {e}"
                        )

        elif "ret_code" in data:
            # Error message
            if data["ret_code"] != 0:
                logger.error(f"Error from {conn_id}: {data}")
                await self._emit("error", conn_id, data)

    async def _send_subscription(
        self,
        conn_id: str,
        channels: List[str],
        op: str = "subscribe"
    ):
        """Send subscription message to WebSocket."""
        ws = self.connections.get(conn_id)
        if not ws:
            logger.warning(f"No connection found for {conn_id}")
            return

        message = {
            "op": op,
            "args": channels
        }

        try:
            await ws.send(json.dumps(message))
            logger.debug(f"Sent {op} to {conn_id}: {channels}")
        except Exception as e:
            logger.error(f"Failed to send {op} to {conn_id}: {e}")

    async def _ping_task(self, conn_id: str):
        """Send periodic ping messages."""
        while self.running and conn_id in self.connections:
            try:
                ws = self.connections.get(conn_id)
                if ws and not ws.closed:
                    pong_waiter = await ws.ping()
                    await asyncio.wait_for(
                        pong_waiter, timeout=self.ping_timeout
                    )
                await asyncio.sleep(self.ping_interval)
            except asyncio.TimeoutError:
                logger.warning(f"Ping timeout for {conn_id}")
                if conn_id in self.connections:
                    asyncio.create_task(self._reconnect(conn_id))
                break
            except Exception as e:
                logger.error(f"Ping error for {conn_id}: {e}")
                break

    def get_connection_status(self) -> Dict[str, Any]:
        """Get status of all connections."""
        return {
            "total_connections": len(self.connections),
            "max_connections": self.max_connections,
            "connections": {
                conn_id: {
                    "state": state.value,
                    "subscriptions": len(
                        self.subscriptions.get(conn_id, set())
                    ),
                    "reconnect_count": self.reconnect_counts.get(
                        conn_id, 0
                    )
                }
                for conn_id, state in self.connection_states.items()
            }
        }
