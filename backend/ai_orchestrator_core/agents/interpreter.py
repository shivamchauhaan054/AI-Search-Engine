"""
Intent Interpreter Agent.

LangGraph node that interprets natural language search queries
using Gemini 1.5 Flash to expand them into semantic search terms.

Key responsibilities:
- Parse user intent from natural language
- Expand queries into semantic terms
- Detect mood, occasion, and style preferences
- Extract filters (color, size, brand, budget)
"""

import time
import asyncio
from typing import Any

from ai_orchestrator_core.schemas.state_schema import (
    GraphState,
    ProductCategory,
    SearchIntent,
    SearchStatus,
)
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.services.cache_service import get_cache_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

NODE_NAME = "intent_interpreter"


class IntentInterpreterAgent:
    """
    Agent responsible for interpreting natural language search queries.

    Uses the "Consultative Clerk" approach to understand:
    - What the customer is truly looking for
    - The context and occasion
    - Style preferences and mood
    - Budget constraints
    """

    def __init__(self) -> None:
        """Initialize the interpreter agent."""
        self.llm_service = get_llm_service()
        self.cache_service = get_cache_service()
        logger.info("Intent Interpreter Agent initialized")

    async def __call__(self, state: GraphState) -> dict[str, Any]:
        """
        Execute the intent interpretation node.

        Args:
            state: Current graph state

        Returns:
            Updated state fields
        """
        start_time = time.time()
        logger.info(
            "Interpreting intent",
            query=state.user_query,
            session_id=state.session_id,
        )

        try:
            # Update status
            state.status = SearchStatus.INTERPRETING
            state.mark_node_visited(NODE_NAME)

            # Check cache first
            cached_intent = await self.cache_service.get_cached_intent(state.user_query)
            if cached_intent:
                logger.info("Using cached intent interpretation")
                intent = self._build_search_intent(state.user_query, cached_intent)
                elapsed_ms = (time.time() - start_time) * 1000
                return {
                    "intent": intent,
                    "intent_confidence": cached_intent.get("confidence", 0.9),
                    "status": SearchStatus.INTERPRETING,
                    "cache_hits": state.cache_hits + 1,
                    "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
                }

            # Call LLM for interpretation with Timeout (Robustness)
            try:
                intent_data = await asyncio.wait_for(
                    self.llm_service.interpret_intent(state.user_query),
                    timeout=8.0 # Increased timeout for deep interpretation
                )
            except asyncio.TimeoutError:
                logger.warning("Intent interpretation timed out, using fallback")
                raise TimeoutError("LLM interpretation timed out")

            # Cache the result
            await self.cache_service.cache_intent(state.user_query, intent_data)

            # Build SearchIntent object
            intent = self._build_search_intent(state.user_query, intent_data)

            # Calculate confidence based on interpretation quality
            confidence = self._calculate_confidence(intent_data)

            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                "Intent interpreted successfully",
                semantic_terms=len(intent.semantic_terms),
                confidence=confidence,
                elapsed_ms=elapsed_ms,
            )

            return {
                "intent": intent,
                "intent_confidence": confidence,
                "status": SearchStatus.INTERPRETING,
                "cache_misses": state.cache_misses + 1,
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
                "progress_message": f"Understanding: {intent.interpreted_query}",
            }

        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            error_msg = str(e)
            logger.error("Intent interpretation failed/timed-out", error=error_msg)

            # Create fallback intent (Robustness)
            # 1. Simple heuristic to clean query (strip "I want", "show me")
            import re
            cleaned_query = re.sub(r"(?i)^(i want|show me|looking for|can you suggest|suggest)\s+", "", state.user_query).strip()
            
            fallback_intent = SearchIntent(
                original_query=state.user_query,
                interpreted_query=cleaned_query, # Use cleaned query
                semantic_terms=cleaned_query.split(), 
                # Empty context
                mood=None,
                occasion=None, 
                budget_range=None,
                style_preferences=[],
                categories=[],
                filters={},
                confidence=0.4, 
            )

            return {
                "intent": fallback_intent,
                "intent_confidence": 0.3,
                "status": SearchStatus.INTERPRETING,
                "errors": [f"Intent interpretation fallback used: {error_msg}"],
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
            }

    def _build_search_intent(
        self,
        original_query: str,
        intent_data: dict[str, Any],
    ) -> SearchIntent:
        """Build a SearchIntent object from LLM response."""
        # Parse categories
        categories = []
        for cat in intent_data.get("categories", []):
            try:
                categories.append(ProductCategory(cat.lower()))
            except ValueError:
                categories.append(ProductCategory.OTHER)

        # Parse budget range
        budget_range = None
        if budget_data := intent_data.get("budget_range"):
            if isinstance(budget_data, list) and len(budget_data) == 2:
                budget_range = (float(budget_data[0]), float(budget_data[1]))

        return SearchIntent(
            original_query=original_query,
            interpreted_query=intent_data.get("interpreted_query", original_query),
            semantic_terms=intent_data.get("semantic_terms", original_query.split()),
            mood=intent_data.get("mood"),
            occasion=intent_data.get("occasion"),
            budget_range=budget_range,
            style_preferences=intent_data.get("style_preferences", []),
            categories=categories,
            filters=intent_data.get("filters", {}),
            confidence=self._calculate_confidence(intent_data),
        )

    def _calculate_confidence(self, intent_data: dict[str, Any]) -> float:
        """Calculate interpretation confidence based on completeness."""
        score = 0.5  # Base score

        # Add points for each populated field
        if intent_data.get("semantic_terms"):
            score += 0.1 * min(len(intent_data["semantic_terms"]) / 5, 1)
        if intent_data.get("mood"):
            score += 0.1
        if intent_data.get("occasion"):
            score += 0.1
        if intent_data.get("categories"):
            score += 0.1
        if intent_data.get("style_preferences"):
            score += 0.1

        return min(score, 1.0)


# =============================================================================
# Node Function for LangGraph
# =============================================================================

_agent: IntentInterpreterAgent | None = None


def get_interpreter_agent() -> IntentInterpreterAgent:
    """Get or create the interpreter agent singleton."""
    global _agent
    if _agent is None:
        _agent = IntentInterpreterAgent()
    return _agent


async def interpret_intent_node(state: GraphState) -> dict[str, Any]:
    """
    LangGraph node function for intent interpretation.

    Args:
        state: Current graph state

    Returns:
        Dictionary of state updates
    """
    agent = get_interpreter_agent()
    return await agent(state)
