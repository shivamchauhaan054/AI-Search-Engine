"""
Recommendations API Routes.

Provides endpoints for personalized product recommendations.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from ai_orchestrator_core.services.llm_service import get_llm_service, LLMService
from ai_orchestrator_core.services.vector_db import get_vector_db_service, VectorDBService
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


class RecommendationRequest(BaseModel):
    """Request model for recommendations."""
    search_history: List[str] = Field(default=[], description="Recent search queries")
    view_history: List[str] = Field(default=[], description="Titles or descriptions of recently viewed products")
    limit: int = Field(default=10, description="Number of recommendations to return")


class RecommendationResponse(BaseModel):
    """Response model for recommendations."""
    product_ids: List[str] = Field(description="List of recommended product IDs")
    debug_info: Optional[dict] = Field(default=None, description="Debug information if enabled")


@router.post("/", response_model=RecommendationResponse)
async def get_recommendations(
    request: RecommendationRequest,
    llm_service: LLMService = Depends(get_llm_service),
    vector_db: VectorDBService = Depends(get_vector_db_service),
):
    """
    Generate personalized recommendations based on user history.
    
    Logic:
    1. Combine search history and view history into a single context string.
    2. Generate an embedding for this context.
    3. Query the vector database for similar products.
    4. Return the list of product IDs.
    """
    try:
        # 1. Construct Context
        # We weigh recent searches and views equally for now, but recent items are naturally more relevant
        # Reverse metrics to prioritize most recent (assuming lists are appended to, so last is newest)
        # Actually, let's just take the last 5 of each to avoid noise.
        
        recent_searches = request.search_history[-5:] if request.search_history else []
        recent_views = request.view_history[-5:] if request.view_history else []
        
        if not recent_searches and not recent_views:
            # Cold start: Return empty list, let backend fall back to "Featured" or "Popular"
            logger.info("No user history provided for recommendations")
            return RecommendationResponse(product_ids=[])

        # Create a rich context string
        # e.g. "Search intent: running shoes, red sneakers. Viewed: Nike Air Max, Adidas Ultraboost."
        context_parts = []
        if recent_searches:
            context_parts.append(f"Search interest: {', '.join(recent_searches)}.")
        if recent_views:
            context_parts.append(f"Recently viewed items: {', '.join(recent_views)}.")
            
        context_text = " ".join(context_parts)
        
        logger.info("Generating recommendations context", context=context_text[:100])

        # 2. Generate Embedding
        embedding = await llm_service.generate_embedding(context_text)

        # 3. Query Vector DB
        # We request slightly more results to allow for filtering/deduplication if needed later
        results = await vector_db.search(
            query_embedding=embedding,
            top_k=request.limit,
            namespace="" # Default namespace
        )
        
        # 4. Extract IDs
        # Filter out low confidence scores if necessary, but valid nearest neighbors are usually good enough
        recommended_ids = [result['id'] for result in results]
        
        logger.info("Recommendations generated", count=len(recommended_ids))
        
        return RecommendationResponse(
            product_ids=recommended_ids,
            debug_info={"context_used": context_text}
        )

    except Exception as e:
        logger.error("Recommendation generation failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate recommendations")
