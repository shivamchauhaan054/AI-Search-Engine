"""
Refinement Agent - Anti-Zero-Search Logic.

LangGraph node that triggers when search results are sparse,
generating alternative search suggestions and broadened queries.

Key responsibilities:
- Detect sparse result conditions
- Generate alternative category suggestions
- Broaden search parameters
- Provide user-friendly refinement options
"""

import time
from typing import Any

from ai_orchestrator_core.schemas.state_schema import (
    GraphState,
    RefinementSuggestion,
    SearchStatus,
)
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

NODE_NAME = "refinement"


class RefinementAgent:
    """
    Agent responsible for Anti-Zero-Search refinement.

    When search results are sparse or empty, this agent:
    - Suggests alternative product categories
    - Broadens search terms
    - Recommends filter adjustments
    """

    def __init__(self) -> None:
        """Initialize the refinement agent."""
        self.llm_service = get_llm_service()
        logger.info("Refinement Agent initialized")

    async def __call__(self, state: GraphState) -> dict[str, Any]:
        """
        Execute the refinement node.

        Args:
            state: Current graph state

        Returns:
            Updated state fields
        """
        start_time = time.time()
        logger.info(
            "Generating refinement suggestions",
            current_results=len(state.products),
            attempt=state.refinement_attempts + 1,
        )

        try:
            # Update status
            state.status = SearchStatus.REFINING
            state.mark_node_visited(NODE_NAME)

            # Check if we've exceeded max refinement attempts
            if state.refinement_attempts >= state.max_refinement_attempts:
                logger.info("Max refinement attempts reached")
                return {
                    "status": SearchStatus.REFINING,
                    "needs_refinement": False,
                    "progress_message": "Search completed with limited results",
                }

            if not state.intent:
                logger.warning("No intent available for refinement")
                return {
                    "status": SearchStatus.REFINING,
                    "needs_refinement": False,
                }

            # Generate refinement suggestions via LLM
            suggestions_data = await self.llm_service.generate_refinement_suggestions(
                query=state.user_query,
                intent=state.intent.model_dump() if state.intent else {},
                result_count=len(state.products),
            )

            # Parse suggestions
            suggestions = []
            for s in suggestions_data:
                suggestion = RefinementSuggestion(
                    suggestion_type=s.get("suggestion_type", "term"),
                    text=s.get("text", ""),
                    action=s.get("action", "add_terms"),
                    parameters=s.get("parameters", {}),
                    confidence=s.get("confidence", 0.5),
                )
                suggestions.append(suggestion)

            # Apply automatic broadening if we have good suggestions
            broadened_terms = self._apply_automatic_broadening(
                state.intent.semantic_terms,
                suggestions,
            )

            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                "Refinement completed",
                suggestion_count=len(suggestions),
                elapsed_ms=elapsed_ms,
            )

            # Update intent with broadened terms if available
            updated_intent = state.intent
            if broadened_terms and updated_intent:
                updated_intent = updated_intent.model_copy(
                    update={"semantic_terms": broadened_terms}
                )

            return {
                "refinement_suggestions": suggestions,
                "refinement_attempts": state.refinement_attempts + 1,
                "intent": updated_intent,
                "status": SearchStatus.REFINING,
                "needs_refinement": False,  # Don't trigger infinite loop
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
                "progress_message": f"Generated {len(suggestions)} alternative suggestions",
            }

        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            logger.error("Refinement failed", error=str(e))

            # Generate fallback suggestions
            fallback_suggestions = self._generate_fallback_suggestions(state)

            return {
                "refinement_suggestions": fallback_suggestions,
                "refinement_attempts": state.refinement_attempts + 1,
                "status": SearchStatus.REFINING,
                "needs_refinement": False,
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
            }

    def _apply_automatic_broadening(
        self,
        current_terms: list[str],
        suggestions: list[RefinementSuggestion],
    ) -> list[str]:
        """
        Automatically broaden search terms based on suggestions.

        Returns expanded term list for retry.
        """
        broadened = list(current_terms)

        for suggestion in suggestions:
            if suggestion.action == "add_terms":
                new_terms = suggestion.parameters.get("terms", [])
                broadened.extend(new_terms)
            elif suggestion.action == "broaden_category":
                # Add category-related terms
                category = suggestion.parameters.get("category", "")
                if category:
                    broadened.append(category)

        # Remove duplicates while preserving order
        seen = set()
        unique_terms = []
        for term in broadened:
            if term.lower() not in seen:
                seen.add(term.lower())
                unique_terms.append(term)

        return unique_terms

    def _generate_fallback_suggestions(
        self,
        state: GraphState,
    ) -> list[RefinementSuggestion]:
        """Generate fallback suggestions when LLM fails."""
        suggestions = []

        # Broader category suggestion
        if state.intent and state.intent.categories:
            category = state.intent.categories[0].value
            suggestions.append(
                RefinementSuggestion(
                    suggestion_type="category",
                    text=f"Try browsing all {category} products",
                    action="broaden_category",
                    parameters={"category": category},
                    confidence=0.6,
                )
            )

        # Remove filters suggestion
        if state.intent and state.intent.filters:
            suggestions.append(
                RefinementSuggestion(
                    suggestion_type="filter",
                    text="Try removing some filters",
                    action="remove_filter",
                    parameters={"remove_all": True},
                    confidence=0.5,
                )
            )

        # Alternative terms suggestion
        if state.intent and state.intent.semantic_terms:
            suggestions.append(
                RefinementSuggestion(
                    suggestion_type="term",
                    text="Try different search terms",
                    action="add_terms",
                    parameters={"terms": ["popular", "bestseller", "trending"]},
                    confidence=0.4,
                )
            )

        return suggestions


# =============================================================================
# Node Function for LangGraph
# =============================================================================

_agent: RefinementAgent | None = None


def get_refinement_agent() -> RefinementAgent:
    """Get or create the refinement agent singleton."""
    global _agent
    if _agent is None:
        _agent = RefinementAgent()
    return _agent


async def refine_search_node(state: GraphState) -> dict[str, Any]:
    """
    LangGraph node function for search refinement.

    Args:
        state: Current graph state

    Returns:
        Dictionary of state updates
    """
    agent = get_refinement_agent()
    return await agent(state)
