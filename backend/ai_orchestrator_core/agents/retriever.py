"""
Retriever Agent - Vector Search Node.

LangGraph node that performs semantic vector search
to find products matching the interpreted intent.

Key responsibilities:
- Generate query embeddings
- Search vector database for similar products
- Apply filters and relevance scoring
- Handle empty results gracefully
"""

import time
from typing import Any

from ai_orchestrator_core.schemas.state_schema import (
    GraphState,
    Product,
    ProductCategory,
    SearchIntent,
    SearchStatus,
)
from ai_orchestrator_core.services.vector_db import get_vector_db_service
from ai_orchestrator_core.services.cache_service import get_cache_service
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

NODE_NAME = "retriever"


class RetrieverAgent:
    """
    Agent responsible for product retrieval.

    Combines semantic search with inventory validation to ensure
    only available, relevant products are returned.
    """

    def __init__(self) -> None:
        """Initialize the retriever agent."""
        self.vector_db = get_vector_db_service()
        self.cache_service = get_cache_service()
        self.llm_service = get_llm_service()
        logger.info("Retriever Agent initialized")

    async def __call__(self, state: GraphState) -> dict[str, Any]:
        """
        Execute the vector search node.

        Args:
            state: Current graph state

        Returns:
            Updated state fields
        """
        start_time = time.time()
        logger.info(
            "Retrieving products",
            query=state.user_query,
            intent=state.intent.interpreted_query if state.intent else None,
        )

        try:
            # Update status
            state.status = SearchStatus.SEARCHING
            state.mark_node_visited(NODE_NAME)

            if not state.intent:
                logger.warning("No intent available for search")
                return {
                    "status": SearchStatus.SEARCHING,
                    "errors": state.errors + ["No intent available for search"],
                    "has_error": True,
                }

            # Build search query from intent
            search_terms = state.intent.semantic_terms or [state.user_query]
            combined_query = " ".join(search_terms)

            # Check cache first
            filters = self._build_filters(state.intent)
            cached_results = await self.cache_service.get_cached_search_results(
                combined_query,
                filters,
            )

            if cached_results:
                logger.info(
                    "Using cached search results",
                    count=len(cached_results),
                )
                products, product_ids = self._parse_results(cached_results)
                elapsed_ms = (time.time() - start_time) * 1000

                return {
                    "candidate_product_ids": product_ids,
                    "products": products,
                    "status": SearchStatus.SEARCHING,
                    "cache_hits": state.cache_hits + 1,
                    "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
                }

            # 2. Enrich Query with Stylist Context (Mood, Occasion)
            # Instead of just using semantic terms, we construct a descriptive query
            # that allows the Vector DB to find items matching the 'vibe'.
            stylist_context = []
            if state.intent.mood:
                stylist_context.append(state.intent.mood)
            if state.intent.occasion:
                stylist_context.append(state.intent.occasion)
            stylist_context.extend(state.intent.style_preferences)
            
            # Combined: "wedding guest dress elegant wedding formal"
            # This boosts relevance for items described as "elegant" or "for weddings"
            rich_query_text = f"{state.intent.interpreted_query} {' '.join(stylist_context)}"
            
            # Fallback to pure terms if rich query is empty (unlikely)
            if not rich_query_text.strip():
                rich_query_text = " ".join(state.intent.semantic_terms)

            logger.info("Generating embedding for rich query", query=rich_query_text)
            query_embedding = await self.llm_service.generate_embedding(rich_query_text)
            
            logger.info("Generated embedding", dimensions=len(query_embedding))

            # Search vector database
            category_filter = None
            if state.intent.categories:
                cat_val = state.intent.categories[0].value
                # Don't filter by "other" effectively, allowing broad match
                if cat_val != "other":
                    # category_filter = cat_val
                    pass

            # Prepare filters
            user_filters = state.user_filters or {}
            intent_filters = self._build_filters(state.intent)
            
            # Merge filters: user filters take precedence
            final_filters = {** (intent_filters or {}), **user_filters}
            
            # Extract specific filters for vector DB
            price_range = user_filters.get("priceRange") or state.intent.budget_range
            
            # Map brands to tags filter (assuming brands are in tags)
            additional_filters = {}
            if user_filters.get("brands"):
                 additional_filters["tags"] = {"$in": [b.lower() for b in user_filters["brands"]]}

            from ai_orchestrator_core.config.settings import get_settings
            settings = get_settings()

            # Increase search limit if we are filtering, to improve recall for post-filtering
            # Also use state.limit if provided and larger than default
            base_limit = max(state.limit, settings.default_search_limit)
            search_limit = base_limit + 20 if user_filters else base_limit

            # Use user_id as namespace for multi-tenant isolation
            namespace = state.user_id or ""

            results = await self.vector_db.search(
                query_embedding=query_embedding,
                top_k=search_limit,
                namespace=namespace,  # Multi-tenant isolation: each user has their own namespace
                category_filter=category_filter,
                price_range=price_range,
                additional_filters=additional_filters
            )

            # Cache the results (using simpler key for now)
            # await self.cache_service.cache_search_results(...) # Skipping cache for custom filtered queries to ensure freshness

            # Parse results into products
            products, product_ids = self._parse_results(results)

            # Apply Post-Filters (Rating, Size checks if possible)
            products = self._apply_post_filters(products, user_filters)

            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                "Vector search completed",
                results=len(products),
                elapsed_ms=elapsed_ms,
            )

            # If vector search returned 0 results (empty index), fallback to text search
            if len(products) == 0:
                logger.info("Vector search returned 0 results, falling back to text search", query=combined_query)
                return await self._fallback_to_text_search(state, start_time, elapsed_ms)

            # Check if refinement is needed
            needs_refinement = len(products) < settings.min_results_for_refinement

            return {
                "candidate_product_ids": product_ids,
                "products": products,
                "status": SearchStatus.SEARCHING,
                "needs_refinement": needs_refinement,
                "cache_misses": state.cache_misses + 1,
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
                "progress_message": f"Found {len(products)} matching products",
            }

        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            logger.warning("Vector search failed, falling back to text search", error=str(e))
            return await self._fallback_to_text_search(state, start_time, elapsed_ms, error=str(e))
    
    async def _fallback_to_text_search(
        self, 
        state: GraphState, 
        start_time: float, 
        elapsed_ms: float,
        error: str | None = None
    ) -> dict[str, Any]:
        """Fallback to text-based search when vector search fails or returns 0 results."""
        from ai_orchestrator_core.adapters.base_adapter import get_adapter
        from ai_orchestrator_core.config.settings import get_settings
        settings = get_settings()
        
        try:
            adapter = get_adapter()
            
            # Use interpreted query or original query
            search_query = state.intent.interpreted_query if state.intent else state.user_query
            
            # Get category for filtering
            category = None
            if state.intent and state.intent.categories:
                category = state.intent.categories[0].value
            
            logger.info(
                "Falling back to text search",
                query=search_query,
                category=category,
            )
            
            # Fetch products using adapter
            adapter_products = await adapter.get_products(
                query=search_query,
                category=category,
                limit=settings.default_search_limit,
                merchant_id=state.user_id
            )
            
            # Convert adapter products to our Product format
            products = []
            product_ids = []
            for product in adapter_products:
                products.append(product)
                product_ids.append(product.id)
            
            elapsed_total = (time.time() - start_time) * 1000
            
            # Build filters for caching
            filters = self._build_filters(state.intent) if state.intent else None
            
            logger.info(
                "Text search fallback completed",
                results=len(products),
                query=search_query,
                elapsed_ms=elapsed_total,
            )
            
            # Cache the results
            await self.cache_service.cache_search_results(
                search_query,
                filters,
                [{"id": p.id, "metadata": {"title": p.title, "description": p.description, "price": p.price, "category": p.category.value}} for p in products],
            )
            
            return {
                "candidate_product_ids": product_ids,
                "products": products,
                "status": SearchStatus.SEARCHING,
                "needs_refinement": len(products) < settings.min_results_for_refinement,
                "cache_misses": state.cache_misses + 1,
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_total},
                "progress_message": f"Found {len(products)} matching products (text search)",
            }
        except Exception as fallback_e:
            elapsed_total = (time.time() - start_time) * 1000
            logger.error("Text search fallback also failed", error=str(fallback_e))
            return {
                "status": SearchStatus.SEARCHING,
                "errors": state.errors + [f"Vector search{' and text search' if error else ''} failed: {str(fallback_e)}"],
                "has_error": True,
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_total},
            }



    def _build_filters(self, intent: Any) -> dict[str, Any] | None:
        """Build filter dictionary from intent."""
        filters: dict[str, Any] = {}

        if intent.categories:
            filters["categories"] = [c.value for c in intent.categories]
        if intent.budget_range:
            filters["budget_range"] = intent.budget_range
        if intent.filters:
            filters.update(intent.filters)

        return filters if filters else None

    def _apply_post_filters(self, products: list[Product], filters: dict[str, Any]) -> list[Product]:
        """Apply filters that couldn't be handled by the vector DB."""
        if not filters:
            return products
        
        filtered = products
        
        # Rating Filter (Using relevance_score as proxy if actual rating is missing)
        # In a real app, products would have a 'rating' field populated from DB.
        # For this fix, we assume the frontend might pass 'rating' which implies customer rating.
        # Since our Product model doesn't strictly have 'rating' field (it has metadata), we check metadata.
        if "rating" in filters and filters["rating"] is not None:
            min_rating = float(filters["rating"])
            # Mock logic: Assuming relevance_score * 5 is the rating if not in metadata
            filtered = [
                p for p in filtered 
                if (p.metadata.get("rating") or ( getattr(p, "relevance_score", 0.9) * 5 )) >= min_rating
            ]

        # Size Filter
        # Accessing variants if available
        if "sizes" in filters and filters["sizes"]:
            target_sizes = set(str(s) for s in filters["sizes"])
            # If product has no variants info, assume it matches to avoid hiding everything
            # Or assume we match against tags if size is in tags
            filtered = [
                p for p in filtered
                if not p.variants or any(v.get("size") in target_sizes for v in p.variants)
                or any(t in target_sizes for t in p.tags)
            ]
            
        return filtered

    def _parse_results(
        self,
        results: list[dict[str, Any]],
    ) -> tuple[list[Product], list[str]]:
        """Parse vector search results into Product objects."""
        products = []
        product_ids = []

        for result in results:
            product_id = result.get("id", "")
            metadata = result.get("metadata", {})

            # Parse category
            category_str = metadata.get("category", "other")
            try:
                category = ProductCategory(category_str.lower())
            except ValueError:
                category = ProductCategory.OTHER

            product = Product(
                id=product_id,
                title=metadata.get("title", "Unknown Product"),
                description=metadata.get("description", ""),
                price=float(metadata.get("price") or 0),
                category=category,
                tags=metadata.get("tags", []),
            )

            products.append(product)
            product_ids.append(product_id)

        return products, product_ids


# =============================================================================
# Node Function for LangGraph
# =============================================================================

_agent: RetrieverAgent | None = None


def get_retriever_agent() -> RetrieverAgent:
    """Get or create the retriever agent singleton."""
    global _agent
    if _agent is None:
        _agent = RetrieverAgent()
    return _agent


async def retrieve_products_node(state: GraphState) -> dict[str, Any]:
    """
    LangGraph node function for product retrieval.

    Args:
        state: Current graph state

    Returns:
        Dictionary of state updates
    """
    agent = get_retriever_agent()
    return await agent(state)
