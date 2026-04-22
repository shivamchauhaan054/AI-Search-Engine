"""
Tagging Graph - Batch AI Semantic Tagging Workflow.

LangGraph workflow for processing products and enriching them
with AI-generated semantic tags for improved search.

Features:
- Batch processing of products
- LLM-based tag generation
- Vector database updates
- Progress tracking
"""

import asyncio
import time
import uuid
from typing import Any, Literal

from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

from ai_orchestrator_core.adapters.base_adapter import get_adapter
from ai_orchestrator_core.schemas.state_schema import Product
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.services.vector_db import get_vector_db_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)


# =============================================================================
# Tagging State Schema
# =============================================================================


class TaggingState(BaseModel):
    """State for the tagging workflow."""

    # Request info
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    batch_size: int = Field(default=10)

    # Products to process
    pending_products: list[Product] = Field(default_factory=list)
    current_product: Product | None = Field(default=None)
    processed_products: list[Product] = Field(default_factory=list)
    failed_products: list[str] = Field(default_factory=list)

    # Generated tags
    generated_tags: dict[str, list[str]] = Field(default_factory=dict)

    # Workflow status
    status: str = Field(default="pending")
    progress: float = Field(default=0.0)
    current_step: str = Field(default="")

    # Metrics
    total_products: int = Field(default=0)
    products_tagged: int = Field(default=0)
    products_failed: int = Field(default=0)
    elapsed_ms: float = Field(default=0.0)

    # Errors
    errors: list[str] = Field(default_factory=list)


# =============================================================================
# Node Functions
# =============================================================================


async def fetch_products_node(state: TaggingState) -> dict[str, Any]:
    """Fetch products that need tagging from the adapter."""
    logger.info("Fetching products for tagging", batch_size=state.batch_size)

    try:
        adapter = get_adapter()
        products = await adapter.get_products(limit=state.batch_size)

        # Filter to products without semantic tags
        products_to_tag = [
            p for p in products
            if not p.semantic_tags or len(p.semantic_tags) < 3
        ]

        logger.info(
            "Products fetched for tagging",
            total=len(products),
            need_tagging=len(products_to_tag),
        )

        return {
            "pending_products": products_to_tag,
            "total_products": len(products_to_tag),
            "status": "fetching_complete",
            "current_step": "Products loaded",
        }

    except Exception as e:
        logger.error("Failed to fetch products", error=str(e))
        return {
            "status": "failed",
            "errors": [f"Failed to fetch products: {str(e)}"],
        }


async def tag_product_node(state: TaggingState) -> dict[str, Any]:
    """Generate semantic tags for the current product."""
    if not state.pending_products:
        return {
            "status": "tagging_complete",
            "current_step": "All products tagged",
        }

    # Get next product
    current_product = state.pending_products[0]
    remaining_products = state.pending_products[1:]

    logger.info(
        "Tagging product",
        product_id=current_product.id,
        title=current_product.title[:50],
    )

    try:
        llm_service = get_llm_service()

        # Generate semantic tags
        tags = await llm_service.generate_semantic_tags(
            title=current_product.title,
            description=current_product.description,
            category=current_product.category.value,
            price=current_product.price,
        )

        # Update product with new tags
        tagged_product = current_product.model_copy(
            update={"semantic_tags": tags}
        )

        # Calculate progress
        total = state.total_products
        done = state.products_tagged + 1
        progress = (done / total * 100) if total > 0 else 100

        logger.info(
            "Product tagged",
            product_id=current_product.id,
            tag_count=len(tags),
            progress=f"{progress:.1f}%",
        )

        return {
            "pending_products": remaining_products,
            "current_product": tagged_product,
            "processed_products": state.processed_products + [tagged_product],
            "generated_tags": {
                **state.generated_tags,
                current_product.id: tags,
            },
            "products_tagged": done,
            "progress": progress,
            "status": "tagging",
            "current_step": f"Tagged: {current_product.title[:30]}...",
        }

    except Exception as e:
        logger.error(
            "Failed to tag product",
            product_id=current_product.id,
            error=str(e),
        )

        return {
            "pending_products": remaining_products,
            "failed_products": state.failed_products + [current_product.id],
            "products_failed": state.products_failed + 1,
            "progress": ((state.products_tagged + 1) / state.total_products * 100)
            if state.total_products > 0
            else 100,
            "errors": state.errors + [f"Failed to tag {current_product.id}: {str(e)}"],
        }


async def update_platform_node(state: TaggingState) -> dict[str, Any]:
    """Update the e-commerce platform with new tags."""
    logger.info(
        "Updating platform with tags",
        product_count=len(state.processed_products),
    )

    try:
        adapter = get_adapter()
        update_count = 0

        for product in state.processed_products:
            if product.semantic_tags:
                success = await adapter.update_product_tags(
                    product.id,
                    product.semantic_tags,
                )
                if success:
                    update_count += 1

        logger.info("Platform updated", updated=update_count)

        return {
            "status": "platform_updated",
            "current_step": f"Updated {update_count} products on platform",
        }

    except Exception as e:
        logger.error("Failed to update platform", error=str(e))
        return {
            "errors": state.errors + [f"Platform update failed: {str(e)}"],
        }


async def update_vector_db_node(state: TaggingState) -> dict[str, Any]:
    """Update vector database with new embeddings."""
    logger.info(
        "Updating vector database",
        product_count=len(state.processed_products),
    )

    try:
        vector_db = get_vector_db_service()

        # Generate embeddings for tagged products
        # In production, this would use proper embedding generation
        embeddings = []
        for product in state.processed_products:
            # Create text for embedding
            embed_text = f"{product.title} {product.description} {' '.join(product.semantic_tags)}"

            # Mock embedding (in production, use Gemini embeddings)
            import hashlib
            hash_bytes = hashlib.sha256(embed_text.encode()).digest()
            embedding = [(b / 255.0) * 2 - 1 for b in hash_bytes * 24][:768]
            embeddings.append(embedding)

        # Upsert to vector database
        success = await vector_db.upsert_products(
            products=state.processed_products,
            embeddings=embeddings,
        )

        logger.info("Vector database updated", success=success)

        return {
            "status": "vector_db_updated",
            "current_step": "Vector embeddings updated",
        }

    except Exception as e:
        logger.error("Failed to update vector database", error=str(e))
        return {
            "errors": state.errors + [f"Vector DB update failed: {str(e)}"],
        }


async def finalize_node(state: TaggingState) -> dict[str, Any]:
    """Finalize the tagging workflow."""
    logger.info(
        "Finalizing tagging workflow",
        tagged=state.products_tagged,
        failed=state.products_failed,
    )

    return {
        "status": "completed",
        "progress": 100.0,
        "current_step": f"Completed: {state.products_tagged} tagged, {state.products_failed} failed",
    }


# =============================================================================
# Conditional Edges
# =============================================================================


def check_more_products(state: TaggingState) -> Literal["tag", "update_platform"]:
    """Check if there are more products to tag."""
    if state.pending_products:
        return "tag"
    return "update_platform"


# =============================================================================
# Graph Construction
# =============================================================================


def create_tagging_graph() -> StateGraph:
    """
    Create the tagging workflow graph.

    Flow:
    START → fetch_products → tag_product → [more?] → update_platform → update_vector_db → finalize → END
                               ↑           ↓
                               ←←←← [if more products]

    Returns:
        Compiled StateGraph
    """
    workflow = StateGraph(TaggingState)

    # Add nodes
    workflow.add_node("fetch_products", fetch_products_node)
    workflow.add_node("tag_product", tag_product_node)
    workflow.add_node("update_platform", update_platform_node)
    workflow.add_node("update_vector_db", update_vector_db_node)
    workflow.add_node("finalize", finalize_node)

    # Set entry point
    workflow.set_entry_point("fetch_products")

    # Add edges
    workflow.add_edge("fetch_products", "tag_product")

    # Conditional: more products to tag?
    workflow.add_conditional_edges(
        "tag_product",
        check_more_products,
        {
            "tag": "tag_product",
            "update_platform": "update_platform",
        },
    )

    workflow.add_edge("update_platform", "update_vector_db")
    workflow.add_edge("update_vector_db", "finalize")
    workflow.add_edge("finalize", END)

    return workflow


# =============================================================================
# Execution Functions
# =============================================================================


async def run_batch_tagging(
    batch_size: int = 10,
) -> TaggingState:
    """
    Run the batch tagging workflow.

    Args:
        batch_size: Number of products to process

    Returns:
        Final TaggingState with results
    """
    initial_state = TaggingState(
        batch_size=batch_size,
        status="starting",
    )

    logger.info("Starting batch tagging", batch_size=batch_size)

    start_time = time.time()

    try:
        workflow = create_tagging_graph()
        app = workflow.compile()

        final_state_dict = await app.ainvoke(initial_state.model_dump())
        final_state = TaggingState(**final_state_dict)

        final_state.elapsed_ms = (time.time() - start_time) * 1000

        logger.info(
            "Batch tagging completed",
            tagged=final_state.products_tagged,
            failed=final_state.products_failed,
            elapsed_ms=final_state.elapsed_ms,
        )

        return final_state

    except Exception as e:
        logger.error("Batch tagging failed", error=str(e))

        return TaggingState(
            status="failed",
            errors=[str(e)],
            elapsed_ms=(time.time() - start_time) * 1000,
        )


async def run_batch_tagging_stream(
    batch_size: int = 10,
):
    """
    Run batch tagging with streaming progress updates.

    Yields:
        Progress updates as products are tagged
    """
    initial_state = TaggingState(
        batch_size=batch_size,
        status="starting",
    )

    workflow = create_tagging_graph()
    app = workflow.compile()

    async for event in app.astream_events(
        initial_state.model_dump(),
        version="v2",
    ):
        event_type = event.get("event")

        if event_type == "on_chain_end":
            output = event.get("data", {}).get("output", {})
            yield {
                "progress": output.get("progress", 0),
                "current_step": output.get("current_step", ""),
                "products_tagged": output.get("products_tagged", 0),
                "status": output.get("status", ""),
            }
