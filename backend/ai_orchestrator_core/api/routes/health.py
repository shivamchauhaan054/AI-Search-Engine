"""
Health Check Routes.

Provides health and readiness endpoints for monitoring and orchestration.
"""

from typing import Any

from fastapi import APIRouter

from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("")
async def health_check() -> dict[str, Any]:
    """
    Basic health check endpoint.

    Returns:
        Health status information
    """
    return {
        "status": "healthy",
        "service": "ai-orchestrator-core",
        "version": "1.0.0",
    }


@router.get("/ready")
async def readiness_check() -> dict[str, Any]:
    """
    Readiness check - verifies all dependencies are available.

    Returns:
        Readiness status with dependency checks
    """
    from ai_orchestrator_core.services.cache_service import get_cache_service
    from ai_orchestrator_core.services.vector_db import get_vector_db_service
    from ai_orchestrator_core.services.llm_service import get_llm_service
    from ai_orchestrator_core.adapters.base_adapter import get_adapter

    checks = {}

    # Check cache service
    try:
        cache = get_cache_service()
        checks["cache"] = await cache.health_check()
    except Exception as e:
        logger.warning("Cache health check failed", error=str(e))
        checks["cache"] = False

    # Check vector database
    try:
        vector_db = get_vector_db_service()
        checks["vector_db"] = await vector_db.health_check()
    except Exception as e:
        logger.warning("Vector DB health check failed", error=str(e))
        checks["vector_db"] = False

    # Check LLM service
    try:
        llm = get_llm_service()
        checks["llm"] = await llm.health_check()
    except Exception as e:
        logger.warning("LLM health check failed", error=str(e))
        checks["llm"] = False

    # Check e-commerce adapter
    try:
        adapter = get_adapter()
        checks["adapter"] = await adapter.health_check()
    except Exception as e:
        logger.warning("Adapter health check failed", error=str(e))
        checks["adapter"] = False

    # Overall status
    all_healthy = all(checks.values())

    return {
        "status": "ready" if all_healthy else "degraded",
        "checks": checks,
    }


@router.get("/metrics")
async def metrics() -> dict[str, Any]:
    """
    Basic metrics endpoint.

    Returns:
        Application metrics
    """
    from ai_orchestrator_core.services.cache_service import get_cache_service

    cache = get_cache_service()
    cache_stats = await cache.get_stats()

    return {
        "cache": cache_stats,
    }
