"""
API v1 router configuration.

This module aggregates all API v1 endpoints.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, bots, health, trades, websocket

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(
    auth.router, prefix="/auth", tags=["Authentication"]
)
api_router.include_router(bots.router, prefix="/bots", tags=["Bots"])
api_router.include_router(trades.router, prefix="/trades", tags=["Trades"])
api_router.include_router(
    websocket.router, prefix="/ws", tags=["WebSocket"]
)
