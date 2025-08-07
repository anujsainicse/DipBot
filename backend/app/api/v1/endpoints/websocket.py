"""
WebSocket endpoints for real-time communication.

This module provides WebSocket endpoints for real-time data streaming.
"""

import asyncio
import json
from typing import Dict, Set

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.core.logging import logger
from app.core.security import decode_token

router = APIRouter()


class ConnectionManager:
    """WebSocket connection manager."""

    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        """
        Accept and register WebSocket connection.

        Args:
            websocket: WebSocket connection
            user_id: User ID
        """
        await websocket.accept()

        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()

        self.active_connections[user_id].add(websocket)
        self.user_connections[f"{user_id}:{id(websocket)}"] = websocket

        logger.info(f"WebSocket connected for user {user_id}")

    def disconnect(self, websocket: WebSocket, user_id: str):
        """
        Remove WebSocket connection.

        Args:
            websocket: WebSocket connection
            user_id: User ID
        """
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)

            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

        connection_key = f"{user_id}:{id(websocket)}"
        if connection_key in self.user_connections:
            del self.user_connections[connection_key]

        logger.info(f"WebSocket disconnected for user {user_id}")

    async def send_personal_message(self, message: str, user_id: str):
        """
        Send message to specific user.

        Args:
            message: Message to send
            user_id: User ID
        """
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    logger.error(
                        f"Error sending message to user {user_id}: {e}"
                    )

    async def broadcast(self, message: str):
        """
        Broadcast message to all connected clients.

        Args:
            message: Message to broadcast
        """
        for user_connections in self.active_connections.values():
            for connection in user_connections:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    logger.error(f"Error broadcasting message: {e}")


# Create global connection manager
manager = ConnectionManager()


@router.websocket("/market")
async def websocket_market_data(
    websocket: WebSocket,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for real-time market data.

    Args:
        websocket: WebSocket connection
        token: Authentication token
        db: Database session
    """
    user_id = None

    try:
        # Authenticate user
        payload = decode_token(token)
        user_id = payload.get("sub")

        if not user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        # Connect WebSocket
        await manager.connect(websocket, user_id)

        # Send initial connection success message
        await websocket.send_json({
            "type": "connection",
            "status": "connected",
            "message": "Connected to market data stream"
        })

        # Start market data streaming
        while True:
            try:
                # Receive message from client
                data = await asyncio.wait_for(
                    websocket.receive_text(), timeout=60.0
                )
                message = json.loads(data)

                # Handle different message types
                if message.get("type") == "subscribe":
                    symbols = message.get("symbols", [])
                    await websocket.send_json({
                        "type": "subscription",
                        "status": "success",
                        "symbols": symbols
                    })

                    # Here you would subscribe to actual market data
                    # and stream it to the client

                elif message.get("type") == "unsubscribe":
                    symbols = message.get("symbols", [])
                    await websocket.send_json({
                        "type": "unsubscription",
                        "status": "success",
                        "symbols": symbols
                    })

                elif message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_json({"type": "ping"})

            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })

    except WebSocketDisconnect:
        if user_id:
            manager.disconnect(websocket, user_id)
        logger.info(f"WebSocket disconnected for user {user_id}")

    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if user_id:
            manager.disconnect(websocket, user_id)
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)


@router.websocket("/notifications")
async def websocket_notifications(
    websocket: WebSocket,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for real-time notifications.

    Args:
        websocket: WebSocket connection
        token: Authentication token
        db: Database session
    """
    user_id = None

    try:
        # Authenticate user
        payload = decode_token(token)
        user_id = payload.get("sub")

        if not user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        # Connect WebSocket
        await manager.connect(websocket, user_id)

        # Send initial connection success message
        await websocket.send_json({
            "type": "connection",
            "status": "connected",
            "message": "Connected to notification stream"
        })

        # Keep connection alive and handle messages
        while True:
            try:
                # Wait for messages
                data = await asyncio.wait_for(
                    websocket.receive_text(), timeout=60.0
                )
                message = json.loads(data)

                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_json({"type": "ping"})

            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })

    except WebSocketDisconnect:
        if user_id:
            manager.disconnect(websocket, user_id)
        logger.info(f"WebSocket disconnected for user {user_id}")

    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if user_id:
            manager.disconnect(websocket, user_id)
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
