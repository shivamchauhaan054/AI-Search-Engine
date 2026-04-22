"""
Admin Routes.

Provides administrative AI tools:
- POST /admin/generate-lp - Generate Landing Page Config
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


# =============================================================================
# Request/Response Models
# =============================================================================


class LPGenRequest(BaseModel):
    """Request model for LP generation."""

    topic: str = Field(..., description="Topic or theme for the landing page")


# =============================================================================
# Endpoints
# =============================================================================


@router.post("/generate-lp")
async def generate_landing_page(request: LPGenRequest) -> dict:
    """
    Generate configuration for a dynamic landing page.

    Uses LLM to create titles, keywords, and section queries
    based on a single user topic.
    """
    logger.info("Generate LP request", topic=request.topic)

    llm_service = get_llm_service()

    try:
        config = await llm_service.generate_landing_page(topic=request.topic)
        return config

    except Exception as e:
        logger.error("LP generation failed", topic=request.topic, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate landing page: {str(e)}",
        )
