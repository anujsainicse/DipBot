"""Comprehensive health check endpoint."""
import os
import psutil
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter, Depends, status
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.database import get_db
from app.core.redis import redis_manager
from app.services.bybit.client import BybitClient

router = APIRouter()


async def check_database_health(db: AsyncSession) -> Dict[str, Any]:
    """Check database connectivity and health."""
    try:
        # Execute a simple query
        start = datetime.utcnow()
        await db.execute(text("SELECT 1"))
        latency = (datetime.utcnow() - start).total_seconds() * 1000

        # Get database size
        size_result = await db.execute(
            text("SELECT pg_database_size(current_database()) as size")
        )
        db_size = size_result.scalar()

        # Get connection count
        conn_result = await db.execute(
            text("SELECT count(*) FROM pg_stat_activity")
        )
        conn_count = conn_result.scalar()

        return {
            "status": "healthy",
            "latency_ms": round(latency, 2),
            "database_size_mb": (
                round(db_size / (1024 * 1024), 2) if db_size else 0
            ),
            "active_connections": conn_count or 0,
            "max_connections": 100  # Default PostgreSQL max_connections
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_redis_health() -> Dict[str, Any]:
    """Check Redis connectivity and health."""
    try:
        if not redis_manager.client:
            await redis_manager.connect()

        return await redis_manager.health_check()
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_bybit_health() -> Dict[str, Any]:
    """Check Bybit API connectivity."""
    try:
        async with BybitClient(testnet=True, mock_mode=False) as client:
            start = datetime.utcnow()
            connected = await client.test_connection()
            latency = (datetime.utcnow() - start).total_seconds() * 1000

            if connected:
                # Get server time to verify sync
                server_time = await client.get_server_time()
                local_time = int(datetime.utcnow().timestamp())
                time_diff = abs(server_time - local_time)

                return {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "time_sync_diff_seconds": time_diff,
                    "testnet": True
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": "Connection test failed"
                }
    except Exception as e:
        logger.error(f"Bybit health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


def check_disk_space() -> Dict[str, Any]:
    """Check disk space availability."""
    try:
        disk = psutil.disk_usage('/')

        # Warning thresholds
        warning_threshold = 80
        critical_threshold = 90

        status = "healthy"
        if disk.percent >= critical_threshold:
            status = "critical"
        elif disk.percent >= warning_threshold:
            status = "warning"

        return {
            "status": status,
            "total_gb": round(disk.total / (1024**3), 2),
            "used_gb": round(disk.used / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "used_percent": round(disk.percent, 2)
        }
    except Exception as e:
        logger.error(f"Disk space check failed: {e}")
        return {
            "status": "unknown",
            "error": str(e)
        }


def check_memory_usage() -> Dict[str, Any]:
    """Check memory usage."""
    try:
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        # Warning thresholds
        warning_threshold = 80
        critical_threshold = 90

        status = "healthy"
        if memory.percent >= critical_threshold:
            status = "critical"
        elif memory.percent >= warning_threshold:
            status = "warning"

        # Get process memory
        process = psutil.Process(os.getpid())
        process_memory = process.memory_info()

        return {
            "status": status,
            "system": {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "used_gb": round(memory.used / (1024**3), 2),
                "used_percent": round(memory.percent, 2),
                "swap_used_gb": round(swap.used / (1024**3), 2),
                "swap_percent": round(swap.percent, 2)
            },
            "process": {
                "rss_mb": round(process_memory.rss / (1024**2), 2),
                "vms_mb": round(process_memory.vms / (1024**2), 2),
                "percent": round(process.memory_percent(), 2)
            }
        }
    except Exception as e:
        logger.error(f"Memory check failed: {e}")
        return {
            "status": "unknown",
            "error": str(e)
        }


def check_cpu_usage() -> Dict[str, Any]:
    """Check CPU usage."""
    try:
        # Get system CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()

        # Get process CPU usage
        process = psutil.Process(os.getpid())
        process_cpu = process.cpu_percent(interval=1)

        # Warning thresholds
        warning_threshold = 70
        critical_threshold = 90

        status = "healthy"
        if cpu_percent >= critical_threshold:
            status = "critical"
        elif cpu_percent >= warning_threshold:
            status = "warning"

        # Get load average (Unix only)
        load_avg = None
        try:
            load_avg = os.getloadavg()
        except AttributeError:
            pass  # Not available on Windows

        return {
            "status": status,
            "system": {
                "percent": round(cpu_percent, 2),
                "count": cpu_count,
                "load_average": load_avg if load_avg else None
            },
            "process": {
                "percent": round(process_cpu, 2),
                "threads": process.num_threads()
            }
        }
    except Exception as e:
        logger.error(f"CPU check failed: {e}")
        return {
            "status": "unknown",
            "error": str(e)
        }


@router.get(
    "/health",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Basic health check",
    description="Quick health check endpoint for load balancers"
)
async def health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "DipBot API",
        "version": "1.0.0"
    }


@router.get(
    "/health/detailed",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Detailed health check",
    description="Comprehensive health check with all component statuses"
)
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Comprehensive health check for all system components."""

    # Run all health checks
    checks = {
        "database": await check_database_health(db),
        "redis": await check_redis_health(),
        "bybit_api": await check_bybit_health(),
        "disk_space": check_disk_space(),
        "memory": check_memory_usage(),
        "cpu": check_cpu_usage()
    }

    # Determine overall health status
    overall_status = "healthy"
    unhealthy_components = []
    warning_components = []

    for component, check in checks.items():
        if check["status"] == "unhealthy":
            overall_status = "unhealthy"
            unhealthy_components.append(component)
        elif check["status"] in ["warning", "critical"]:
            if overall_status == "healthy":
                overall_status = "degraded"
            warning_components.append(component)

    # Calculate uptime
    try:
        process = psutil.Process(os.getpid())
        create_time = datetime.fromtimestamp(process.create_time())
        uptime = (datetime.now() - create_time).total_seconds()
    except Exception:
        uptime = 0

    return {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "service": "DipBot API",
        "version": "1.0.0",
        "uptime_seconds": round(uptime, 2),
        "uptime_human": format_uptime(uptime),
        "checks": checks,
        "unhealthy_components": unhealthy_components,
        "warning_components": warning_components
    }


@router.get(
    "/health/ready",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Readiness probe",
    description="Check if service is ready to accept requests"
)
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Readiness probe for Kubernetes."""
    # Check critical components
    db_health = await check_database_health(db)
    redis_health = await check_redis_health()

    if (db_health["status"] != "healthy" or
            redis_health["status"] != "healthy"):
        return {
            "status": "not_ready",
            "timestamp": datetime.utcnow().isoformat(),
            "details": {
                "database": db_health["status"],
                "redis": redis_health["status"]
            }
        }

    return {
        "status": "ready",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get(
    "/health/live",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Liveness probe",
    description="Check if service is alive and responsive"
)
async def liveness_check():
    """Liveness probe for Kubernetes."""
    # Simple check to see if the application is responsive
    try:
        # Check if event loop is responsive
        import asyncio
        await asyncio.sleep(0)

        return {
            "status": "alive",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Liveness check failed: {e}")
        return {
            "status": "dead",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


def format_uptime(seconds: float) -> str:
    """Format uptime in human-readable format."""
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)

    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")

    return " ".join(parts) if parts else "< 1m"
