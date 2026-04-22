"""
Search Graph - Main LangGraph Orchestration for Product Discovery.

Implements the stateful search workflow:
    interpret_intent → vector_search → validate_inventory → [refine_if_sparse] → return_results

Features:
- Conditional edges based on result count
- Error handling with fallback paths
- State persistence for recovery
- Performance metrics tracking
"""

import time
import uuid
from typing import Any, Literal

from langgraph.graph import END, StateGraph

from ai_orchestrator_core.agents.interpreter import interpret_intent_node
from ai_orchestrator_core.agents.retriever import retrieve_products_node
from ai_orchestrator_core.agents.validator import validate_inventory_node
from ai_orchestrator_core.agents.refinement import refine_search_node
from ai_orchestrator_core.agents.personalizer import personalize_search_node  # [NEW]
from ai_orchestrator_core.schemas.state_schema import (
    GraphState,
    InventoryItem,
    SearchResult,
    SearchStatus,
)
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)


# =============================================================================
# Output Preparation Node
# =============================================================================


async def prepare_results_node(state: GraphState) -> dict[str, Any]:
    """
    Final node that prepares search results for output.

    Combines products with inventory data, generates headlines,
    and calculates final latency metrics.
    """
    start_time = time.time()
    logger.info("Preparing final results", product_count=len(state.products))

    try:
        # Build search results with combined data
        search_results: list[SearchResult] = []

        for product in state.products:
            inventory = state.inventory_status.get(product.id)

            # Calculate relevance score
            similarity_score = 0.9  # Would come from vector search
            inventory_boost = 0.1 if inventory and inventory.is_available else 0.0
            relevance_score = similarity_score + inventory_boost

            result = SearchResult(
                product=product,
                inventory=inventory,
                similarity_score=similarity_score,
                relevance_score=min(relevance_score, 1.0),
                match_reasons=product.tags[:3],  # Top matching tags
            )
            search_results.append(result)

        # Sort by relevance score
        search_results.sort(key=lambda r: r.relevance_score, reverse=True)

        # Generate headline if we have results
        headline = ""
        personalized_message = ""
        if search_results and state.intent:
            try:
                llm_service = get_llm_service()
                
                # Auto-detect language from query if not explicitly set
                detected_language = state.language or 'en'
                query_text = state.user_query
                
                # Check if query contains Japanese characters (ひらがな, カタカナ, 漢字)
                has_japanese = any('\u3040' <= char <= '\u309F' or '\u30A0' <= char <= '\u30FF' or '\u4E00' <= char <= '\u9FAF' for char in query_text)
                
                if has_japanese:
                    detected_language = 'ja'
                    logger.info("Detected Japanese in query", query=query_text[:50], original_language=state.language, detected_language=detected_language)
                else:
                    logger.info("Using language from state", query=query_text[:50], language=detected_language)
                
                # Run generations in parallel ideally, but sequential is fine for now
                headline = await llm_service.generate_headline(
                    query=state.user_query,
                    intent=state.intent.model_dump(),
                    result_count=len(search_results),
                    language=detected_language,
                )
                
                context = f"Mood: {state.intent.mood}, Occasion: {state.intent.occasion}"
                personalized_message = await llm_service.generate_personalized_message(
                    query=state.user_query,
                    context=context,
                    result_count=len(search_results),
                    language=detected_language,
                )
                
                logger.info("Generated AI content", headline=headline[:50], message=personalized_message[:50] if personalized_message else None, language=detected_language)
            except Exception as e:
                logger.warning("Content generation failed", error=str(e))
                headline = f"Found {len(search_results)} results for: {state.user_query}"

        elapsed_ms = (time.time() - start_time) * 1000
        total_latency = sum(state.node_timings.values()) + elapsed_ms

        logger.info(
            "Results prepared",
            result_count=len(search_results),
            total_latency_ms=total_latency,
        )

        return {
            "search_results": search_results,
            "streaming_headline": headline,
            "personalized_message": personalized_message,
            "status": SearchStatus.COMPLETED,
            "latency_ms": total_latency,
            "node_timings": {**state.node_timings, "prepare_results": elapsed_ms},
            "progress_message": f"Found {len(search_results)} products!",
        }

    except Exception as e:
        logger.error("Result preparation failed", error=str(e))
        return {
            "status": SearchStatus.FAILED,
            "errors": state.errors + [f"Result preparation failed: {str(e)}"],
            "has_error": True,
        }


# =============================================================================
# Conditional Edge Functions
# =============================================================================


def should_refine(state: GraphState) -> Literal["refine", "prepare"]:
    """
    Determine if refinement is needed based on result count.

    Returns:
        "refine" if results are sparse and refinement hasn't been exhausted
        "prepare" otherwise
    """
    if state.has_error:
        return "prepare"

    if (
        state.needs_refinement
        and state.refinement_attempts < state.max_refinement_attempts
    ):
        logger.info(
            "Triggering refinement",
            result_count=len(state.products),
            attempt=state.refinement_attempts + 1,
        )
        return "refine"

    return "prepare"


def after_refinement(state: GraphState) -> Literal["search", "prepare"]:
    """
    Determine next step after refinement.

    Returns:
        "search" to retry with broadened terms
        "prepare" if max attempts reached
    """
    if state.refinement_attempts >= state.max_refinement_attempts:
        return "prepare"

    # Check if we have new terms to try
    if state.intent and len(state.intent.semantic_terms) > 0:
        return "search"

    return "prepare"


def check_for_errors(state: GraphState) -> Literal["continue", "error"]:
    """Check if there are critical errors that should stop the workflow."""
    if state.has_error and state.error_node in ["interpret_intent", "retrieve"]:
        return "error"
    return "continue"


# =============================================================================
# Error Handling Node
# =============================================================================


async def handle_error_node(state: GraphState) -> dict[str, Any]:
    """Handle errors gracefully and prepare error response."""
    logger.error(
        "Workflow error",
        errors=state.errors,
        error_node=state.error_node,
    )

    return {
        "status": SearchStatus.FAILED,
        "progress_message": "Sorry, something went wrong. Please try again.",
    }


# =============================================================================
# Graph Construction
# =============================================================================


def create_search_graph() -> StateGraph:
    """
    Create the search workflow graph.

    Flow:
    START → personalize → interpret_intent → retrieve → validate → [refine?] → prepare → END
                                                ↓
                                            [if sparse]
                                                ↓
                                             refine → [retry search or prepare]

    Returns:
        Compiled StateGraph ready for execution
    """
    # Create the graph with our state schema
    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("personalizer", personalize_search_node)  # [NEW]
    workflow.add_node("interpret_intent", interpret_intent_node)
    workflow.add_node("retrieve", retrieve_products_node)
    workflow.add_node("validate", validate_inventory_node)
    workflow.add_node("refine", refine_search_node)
    workflow.add_node("prepare_results", prepare_results_node)
    workflow.add_node("handle_error", handle_error_node)

    # Set the entry point
    workflow.set_entry_point("personalizer")  # Start with personalization

    # Add edges
    workflow.add_edge("personalizer", "interpret_intent")  # [NEW]
    workflow.add_edge("interpret_intent", "retrieve")
    workflow.add_edge("retrieve", "validate")

    # Conditional edge after validation - decide if refinement needed
    workflow.add_conditional_edges(
        "validate",
        should_refine,
        {
            "refine": "refine",
            "prepare": "prepare_results",
        },
    )

    # After refinement, either retry search or finalize
    workflow.add_conditional_edges(
        "refine",
        after_refinement,
        {
            "search": "retrieve",
            "prepare": "prepare_results",
        },
    )

    # Terminal edges
    workflow.add_edge("prepare_results", END)
    workflow.add_edge("handle_error", END)

    return workflow


# =============================================================================
# Execution Functions
# =============================================================================


async def run_search(
    query: str,
    session_id: str | None = None,
    user_id: str | None = None,
    auth_token: str | None = None,
    filters: dict[str, Any] | None = None,
    language: str = 'en',
    limit: int = 30,
) -> GraphState:
    """
    Execute a search workflow.

    Args:
        query: User's natural language search query
        session_id: Optional session ID for context
        user_id: Optional user ID for personalization
        auth_token: Optional Auth token for personalized history
        filters: Optional explicit filters from UI
    """
    # Create initial state
    initial_state = GraphState(
        session_id=session_id or str(uuid.uuid4()),
        request_id=str(uuid.uuid4()),
        user_query=query,
        user_id=user_id,
        auth_token=auth_token,
        user_filters=filters or {},
        language=language or 'en',
        limit=limit,
        status=SearchStatus.PENDING,
    )

    logger.info(
        "Starting search workflow",
        query=query,
        language=language,
        session_id=initial_state.session_id,
        request_id=initial_state.request_id,
        user_id=user_id
    )

    # Create and compile the graph
    workflow = create_search_graph()
    app = workflow.compile()

    # Execute the workflow
    start_time = time.time()

    try:
        # Run the graph
        final_state_dict = await app.ainvoke(initial_state.model_dump())

        # Convert back to GraphState
        final_state = GraphState(**final_state_dict)

        total_time = (time.time() - start_time) * 1000
        logger.info(
            "Search workflow completed",
            status=final_state.status,
            result_count=len(final_state.search_results),
            total_time_ms=total_time,
        )

        return final_state

    except Exception as e:
        logger.error("Search workflow failed", error=str(e))

        # Return error state
        return GraphState(
            session_id=initial_state.session_id,
            request_id=initial_state.request_id,
            user_query=query,
            status=SearchStatus.FAILED,
            has_error=True,
            errors=[str(e)],
        )


async def run_search_stream(
    query: str,
    session_id: str | None = None,
):
    """
    Execute search workflow with streaming updates.

    Yields:
        State updates as they occur for real-time UI updates
    """
    # Create initial state
    initial_state = GraphState(
        session_id=session_id or str(uuid.uuid4()),
        request_id=str(uuid.uuid4()),
        user_query=query,
        status=SearchStatus.PENDING,
    )

    # Create and compile the graph
    workflow = create_search_graph()
    app = workflow.compile()

    # Stream the execution
    async for event in app.astream_events(
        initial_state.model_dump(),
        version="v2",
    ):
        event_type = event.get("event")

        if event_type == "on_chain_start":
            node_name = event.get("name", "unknown")
            yield {
                "type": "node_start",
                "node": node_name,
                "timestamp": time.time(),
            }

        elif event_type == "on_chain_end":
            node_name = event.get("name", "unknown")
            output = event.get("data", {}).get("output", {})
            yield {
                "type": "node_end",
                "node": node_name,
                "progress_message": output.get("progress_message", ""),
                "timestamp": time.time(),
            }

        elif event_type == "on_chain_stream":
            # Handle streaming updates
            chunk = event.get("data", {}).get("chunk", {})
            if chunk:
                yield {
                    "type": "stream",
                    "data": chunk,
                    "timestamp": time.time(),
                }


# =============================================================================
# Graph Instance
# =============================================================================

_compiled_graph = None


def get_search_graph():
    """Get or create the compiled search graph."""
    global _compiled_graph
    if _compiled_graph is None:
        workflow = create_search_graph()
        _compiled_graph = workflow.compile()
    return _compiled_graph
