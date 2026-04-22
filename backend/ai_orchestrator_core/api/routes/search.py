"""
Search Routes.

Provides endpoints for AI-powered semantic search:
- POST /search - Execute semantic search
- GET /search/stream - SSE streaming results
- POST /search/refine - Refine previous search
"""

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Header, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from ai_orchestrator_core.schemas.state_schema import SearchResult
from ai_orchestrator_core.workflows.search_graph import run_search, run_search_stream
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.services.session_store import get_session_store
from ai_orchestrator_core.auth.deps import get_current_user_optional
from ai_orchestrator_core.models.user_model import User
from ai_orchestrator_core.services.analytics_service import record_event

logger = get_logger(__name__)

router = APIRouter()
session_store = get_session_store()


# =============================================================================
# Request/Response Models
# =============================================================================


class SearchRequest(BaseModel):
    """Request model for search endpoint."""

    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    session_id: str | None = Field(default=None, description="Session ID for context")
    user_id: str | None = Field(default=None, description="Authenticated User ID")
    filters: dict[str, Any] | None = Field(default=None, description="Optional filters")
    language: str | None = Field(default='en', description="Language preference for responses (e.g., 'en', 'ja')")
    limit: int = Field(default=50, description="Result limit")


class SearchResultResponse(BaseModel):
    """Response model for individual search result."""

    product_id: str
    title: str
    description: str
    price: float
    currency: str
    category: str
    image_url: str | None
    similarity_score: float
    relevance_score: float
    in_stock: bool
    quantity: int | None
    match_reasons: list[str]


class SearchResponse(BaseModel):
    """Response model for search endpoint."""

    request_id: str
    query: str
    headline: str
    personalized_message: str | None = None
    result_count: int
    results: list[SearchResultResponse]
    refinement_suggestions: list[dict[str, Any]]
    facets: dict[str, Any]
    featured_sections: dict[str, list[str]]
    latency_ms: float
    cache_hits: int
    status: str


class RefineRequest(BaseModel):
    """Request model for search refinement."""

    original_query: str = Field(..., description="Original search query")
    refinement_action: str = Field(..., description="Refinement action to apply")
    parameters: dict[str, Any] = Field(default_factory=dict)
    session_id: str | None = Field(default=None)


# =============================================================================
# Endpoints
# =============================================================================


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    authorization: str | None = Header(default=None),
    current_user: User | None = Depends(get_current_user_optional),
) -> SearchResponse:
    """
    Execute a semantic product search.

    Uses the LangGraph workflow to:
    1. Personalize context (using Auth token)
    2. Interpret user intent
    3. Search vector database (with user namespace for isolation)
    4. Validate inventory
    5. Apply refinement if needed

    Returns ranked products with AI-generated headline.
    """
    # Extract token from "Bearer <token>"
    auth_token = None
    if authorization and authorization.startswith("Bearer "):
        auth_token = authorization.split(" ")[1]

    # Extract user_id from authenticated user (if available)
    user_id = None
    if current_user:
        user_id = current_user.id
    elif request.user_id:
        user_id = request.user_id

    logger.info(
        "Search request received",
        query=request.query,
        language=request.language,
        has_auth=bool(auth_token),
        user_id=user_id,
    )

    # Record search in Session Store for Recommendations
    store_id = user_id or request.session_id
    if store_id:
        import time
        session_store.add_search(store_id, request.query, time.time())

    # [OPTIMIZATION] Check Cache First
    from ai_orchestrator_core.services.cache_service import get_cache_service
    import json
    import hashlib
    
    # [OPTIMIZATION] Check Cache First
    # Use direct JSONResponse to skip Pydantic validation overhead for cached results
    from fastapi.responses import JSONResponse
    
    try:
        # Generate cache key
        cache_components = {
            "q": request.query.lower().strip(),
            "f": request.filters,
            "l": request.language,
            "uid": request.user_id or request.session_id, 
        }
        
        cache_key_str = json.dumps(cache_components, sort_keys=True)
        cache_hash = hashlib.md5(cache_key_str.encode()).hexdigest()
        cache_key = f"search_v1:{cache_hash}"
        
        cache = get_cache_service()
        cached_response = await cache.get(cache_key)
        
        if cached_response:
             logger.info("Returning cached search response", key=cache_key)
             # Update metadata for the new request
             cached_response["request_id"] = str(uuid.uuid4())
             cached_response["cache_hits"] = cached_response.get("cache_hits", 0) + 1
             cached_response["latency_ms"] = 0 
             # Record analytics (best-effort)
             try:
                 if user_id:
                     await record_event(
                         user_id=user_id,
                         event_type="search",
                         query=request.query,
                         results_count=int(cached_response.get("result_count", 0)),
                         latency_ms=float(cached_response.get("latency_ms", 0)),
                         cache_hit=True,
                     )
             except Exception as e:
                 logger.warning("Failed to record analytics event (cached)", error=str(e))
             
             return JSONResponse(content=cached_response)
             
    except Exception as e:
        logger.warning(f"Cache lookup failed: {e}")


    try:
        # Execute the search workflow with user_id for namespace isolation
        final_state = await run_search(
            query=request.query,
            session_id=request.session_id,
            user_id=user_id,  # Use extracted user_id for namespace isolation
            auth_token=auth_token,  # Pass token for personalization
            filters=request.filters, # Pass explicit filters
            language=request.language or 'en', # Pass language preference
            limit=request.limit,  # Pass limit
        )

        # Convert search results to response format
        results = []
        for sr in final_state.search_results:
            result = SearchResultResponse(
                product_id=sr.product.id,
                title=sr.product.title,
                description=sr.product.description[:200],
                price=sr.product.price,
                currency=sr.product.currency,
                category=sr.product.category.value,
                image_url=sr.product.image_url,
                similarity_score=sr.similarity_score,
                relevance_score=sr.relevance_score,
                in_stock=sr.inventory.is_available if sr.inventory else True,
                quantity=sr.inventory.quantity if sr.inventory else None,
                match_reasons=sr.match_reasons,
            )
            results.append(result)

        # Convert refinement suggestions
        refinements = [
            {
                "type": s.suggestion_type,
                "text": s.text,
                "action": s.action,
                "confidence": s.confidence,
            }
            for s in final_state.refinement_suggestions
        ]

        # Calculate Facets from results
        facets = {
            "categories": {},
            "brands": {},
            "price_ranges": {"0-50": 0, "50-100": 0, "100-200": 0, "200+": 0},
            "ratings": {"4+": 0, "3+": 0},
        }
        
        for res in results:
            # Category
            cat = res.category
            facets["categories"][cat] = facets["categories"].get(cat, 0) + 1
            
            # Price
            p = res.price
            if p < 50: facets["price_ranges"]["0-50"] += 1
            elif p < 100: facets["price_ranges"]["50-100"] += 1
            elif p < 200: facets["price_ranges"]["100-200"] += 1
            else: facets["price_ranges"]["200+"] += 1

        # Identify Featured Sections (Mock logic based on results availability)
        import random
        all_ids = [r.product_id for r in results]
        
        trending = random.sample(all_ids, min(3, len(all_ids))) if all_ids else []
        bestsellers = random.sample(all_ids, min(3, len(all_ids))) if all_ids else [] 
        
        featured_sections = {
            "trending": trending,
            "bestsellers": bestsellers,
            "most_loved": [r.product_id for r in results if r.relevance_score > 0.8][:3]
        }

        response_obj = SearchResponse(
            request_id=final_state.request_id,
            query=request.query,
            headline=final_state.streaming_headline or f"Results for: {request.query}",
            personalized_message=final_state.personalized_message,
            result_count=len(results),
            results=results,
            refinement_suggestions=refinements,
            facets=facets,
            featured_sections=featured_sections,
            latency_ms=final_state.latency_ms,
            cache_hits=final_state.cache_hits,
            status=final_state.status.value,
        )
        
        # Record analytics (best-effort)
        try:
            if user_id:
                await record_event(
                    user_id=user_id,
                    event_type="search",
                    query=request.query,
                    results_count=len(results),
                    latency_ms=final_state.latency_ms,
                    cache_hit=False,
                )
        except Exception as e:
            logger.warning("Failed to record analytics event", error=str(e))
        
        # [OPTIMIZATION] Cache the successful response
        try:
            # Cache for 1 hour by default
            await cache.set(cache_key, response_obj.model_dump(), ttl_seconds=3600)
        except Exception as e:
            logger.warning("Cache write failed", error=str(e))
            
        return response_obj

    except Exception as e:
        logger.error("Search failed", query=request.query, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}",
        )


@router.get("/stream")
async def search_stream(
    query: str,
    session_id: str | None = None,
    authorization: str | None = Header(default=None),
    current_user: User | None = Depends(get_current_user_optional),
) -> EventSourceResponse:
    """
    Execute search with Server-Sent Events streaming.

    Provides real-time updates as the search progresses:
    - Node start/end events
    - Progress messages
    - Streaming headline generation
    - Final results

    Client Example:
        const evtSource = new EventSource('/search/stream?query=outdoor+wedding');
        evtSource.onmessage = (event) => console.log(JSON.parse(event.data));
    """
    logger.info(
        "Streaming search request",
        query=query,
        session_id=session_id,
    )

    # Best-effort analytics: record that a streaming search was started.
    try:
        user_id = current_user.id if current_user else None
        if user_id:
            await record_event(
                user_id=user_id,
                event_type="search",
                query=query,
                metadata={"stream": True},
            )
    except Exception as e:
        logger.warning("Failed to record analytics event (stream)", error=str(e))

    async def event_generator():
        """Generate SSE events for the search workflow."""
        try:
            async for event in run_search_stream(query, session_id):
                yield {
                    "event": event.get("type", "update"),
                    "data": event,
                }

        except Exception as e:
            logger.error("Streaming search failed", error=str(e))
            yield {
                "event": "error",
                "data": {"error": str(e)},
            }

    return EventSourceResponse(event_generator())


@router.post("/refine")
async def refine_search(request: RefineRequest) -> SearchResponse:
    """
    Refine a previous search with new parameters.

    Applies refinement suggestions from Anti-Zero-Search logic:
    - Broaden categories
    - Add related terms
    - Remove restrictive filters
    """
    logger.info(
        "Refinement request",
        query=request.original_query,
        action=request.refinement_action,
    )

    # Modify query based on refinement action
    modified_query = request.original_query

    if request.refinement_action == "broaden_category":
        category = request.parameters.get("category", "")
        if category:
            modified_query = f"{modified_query} {category}"

    elif request.refinement_action == "add_terms":
        terms = request.parameters.get("terms", [])
        if terms:
            modified_query = f"{modified_query} {' '.join(terms)}"

    elif request.refinement_action == "remove_filter":
        # For now, just use the original query without modifications
        pass

    # Execute refined search
    search_request = SearchRequest(
        query=modified_query,
        session_id=request.session_id,
    )

    return await search(search_request)


@router.get("/suggestions")
async def get_search_suggestions(
    query: str,
    limit: int = 5,
) -> dict[str, Any]:
    """
    Get search suggestions/autocomplete.

    Returns popular or related search terms based on partial query.
    """
    logger.info("Suggestion request", query=query)

    # For now, return mock suggestions
    # In production, this would query search analytics or use an ML model
    suggestions = [
        f"{query} dress",
        f"{query} shoes",
        f"{query} accessories",
        f"elegant {query}",
        f"casual {query}",
    ][:limit]

    return {
        "query": query,
        "suggestions": suggestions,
    }

@router.post("/fast", response_model=SearchResponse)
async def fast_search(
    request: SearchRequest,
    current_user: User | None = Depends(get_current_user_optional),
) -> SearchResponse:
    """
    Execute a FAST vector search (Lightweight, No LLM).
    
    Bypasses LangGraph/OpenAI. Uses Vector DB directly.
    Target Latency: < 200ms
    """
    import time
    import uuid
    from ai_orchestrator_core.services.vector_db import get_vector_db_service
    from ai_orchestrator_core.services.llm_service import get_llm_service
    
    start_time = time.time()
    
    # Resolve IDs
    user_id = None
    if current_user:
        user_id = current_user.id
    elif request.user_id:
        user_id = request.user_id
        
    # Namespace is CRITICAL for SaaS isolation
    # If no user_id, we default to "public" or similar, but for SaaS we might want to return empty or specific public namespace
    # For now, if no user, we assume "default" or "public"
    namespace = user_id or "default"
    
    vector_db = get_vector_db_service()
    llm_service = get_llm_service()
    
    # 1. Generate Embedding
    # We need an embedding for the query. Since this is "fast" path, we still need an embedding model.
    # If using OpenAI, it adds latency.
    # For truly fast search, we might cache common query embeddings or use a faster local model service if available.
    # Here we assume llm_service.generate_embedding is acceptable (~200ms).
    try:
        query_embedding = await llm_service.generate_embedding(request.query)
    except Exception as e:
         logger.error(f"Fast search embedding failed: {e}")
         raise HTTPException(status_code=500, detail="Search unavailable")

    # 2. Vector Search
    # Top K can be passed in params
    raw_results = await vector_db.search(
        query_embedding=query_embedding, 
        top_k=request.limit or 20, 
        namespace=namespace
    )
    
    # 3. Format Results
    results = []
    for r in raw_results:
        # VectorDB returns {id, score, metadata}
        meta = r.get("metadata", {})
        results.append(SearchResultResponse(
            product_id=r["id"],
            title=meta.get("title", "Unknown Product"),
            description=meta.get("description", ""),
            price=float(meta.get("price", 0.0)),
            currency="USD",
            category=meta.get("category", "Uncategorized"),
            image_url=meta.get("image_url"),
            similarity_score=r["score"],
            relevance_score=r["score"],
            in_stock=True, # Assume stock for fast path
            quantity=None,
            match_reasons=["Vector Match"]
        ))
        
    latency = (time.time() - start_time) * 1000

    # Record analytics (best-effort)
    try:
        if user_id:
            await record_event(
                user_id=user_id,
                event_type="search",
                query=request.query,
                results_count=len(results),
                latency_ms=latency,
                metadata={"fast": True},
            )
    except Exception as e:
        logger.warning("Failed to record analytics event (fast)", error=str(e))
    
    return SearchResponse(
        request_id=str(uuid.uuid4()),
        query=request.query,
        headline=f"Results for '{request.query}'",
        result_count=len(results),
        results=results,
        refinement_suggestions=[],
        facets={}, 
        featured_sections={},
        latency_ms=latency,
        cache_hits=0,
        status="success"
    )
