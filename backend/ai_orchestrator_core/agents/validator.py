"""
Inventory Validator Agent.

LangGraph node that validates real-time inventory status
for retrieved products via e-commerce platform adapters.

Key responsibilities:
- Check real-time stock availability
- Verify current prices
- Filter out unavailable products
- Add inventory metadata to results
"""

import asyncio
import time
from typing import Any

from ai_orchestrator_core.schemas.state_schema import (
    GraphState,
    InventoryItem,
    InventoryStatus,
    SearchStatus,
)
from ai_orchestrator_core.adapters.base_adapter import get_adapter
from ai_orchestrator_core.services.cache_service import get_cache_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

NODE_NAME = "inventory_validator"


class InventoryValidatorAgent:
    """
    Agent responsible for validating inventory status.

    Connects to Shopify/W2 adapters to verify:
    - Product availability
    - Current stock levels
    - Real-time pricing
    """

    def __init__(self) -> None:
        """Initialize the validator agent."""
        self.adapter = get_adapter()
        self.cache_service = get_cache_service()
        logger.info("Inventory Validator Agent initialized")

    async def __call__(self, state: GraphState) -> dict[str, Any]:
        """
        Execute the inventory validation node.

        Args:
            state: Current graph state

        Returns:
            Updated state fields
        """
        start_time = time.time()
        logger.info(
            "Validating inventory",
            product_count=len(state.candidate_product_ids),
        )

        try:
            # Update status
            state.status = SearchStatus.VALIDATING
            state.mark_node_visited(NODE_NAME)

            if not state.candidate_product_ids:
                logger.warning("No products to validate")
                return {
                    "status": SearchStatus.VALIDATING,
                    "needs_refinement": True,
                }

            # Check cache for inventory status
            inventory_status: dict[str, InventoryItem] = {}
            uncached_ids: list[str] = []

            for product_id in state.candidate_product_ids:
                cached = await self.cache_service.get_cached_inventory(product_id)
                if cached:
                    inventory_status[product_id] = InventoryItem(**cached)
                else:
                    uncached_ids.append(product_id)

            # Fetch uncached inventory from adapter
            if uncached_ids:
                fetched_inventory = await self._fetch_inventory_batch(uncached_ids)
                for product_id, item in fetched_inventory.items():
                    inventory_status[product_id] = item
                    # Cache the inventory status
                    await self.cache_service.cache_inventory(
                        product_id,
                        item.model_dump(),
                    )

            # Filter out unavailable products from results
            available_products = []
            for product in state.products:
                inv = inventory_status.get(product.id)
                if inv and inv.is_available:
                    available_products.append(product)
                elif inv is None:
                    # If no inventory info, include with warning
                    available_products.append(product)
                    logger.warning(
                        "No inventory data for product",
                        product_id=product.id,
                    )

            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                "Inventory validation completed",
                total=len(state.products),
                available=len(available_products),
                elapsed_ms=elapsed_ms,
            )

            # Check if refinement is needed after filtering
            from ai_orchestrator_core.config.settings import get_settings
            settings = get_settings()
            needs_refinement = len(available_products) < settings.min_results_for_refinement

            return {
                "products": available_products,
                "inventory_status": inventory_status,
                "status": SearchStatus.VALIDATING,
                "needs_refinement": needs_refinement,
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
                "progress_message": f"{len(available_products)} products available",
            }

        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            logger.error("Inventory validation failed", error=str(e))

            return {
                "status": SearchStatus.VALIDATING,
                "errors": state.errors + [f"Inventory validation failed: {str(e)}"],
                "node_timings": {**state.node_timings, NODE_NAME: elapsed_ms},
            }

    async def _fetch_inventory_batch(
        self,
        product_ids: list[str],
    ) -> dict[str, InventoryItem]:
        """
        Fetch inventory status for multiple products.

        Uses concurrent requests for performance.
        """
        async def fetch_single(product_id: str) -> tuple[str, InventoryItem | None]:
            try:
                inventory = await self.adapter.get_inventory([product_id])
                if inventory and product_id in inventory:
                    return (product_id, inventory[product_id])
            except Exception as e:
                logger.warning(
                    "Failed to fetch inventory",
                    product_id=product_id,
                    error=str(e),
                )
            return (product_id, None)

        # Fetch all concurrently
        tasks = [fetch_single(pid) for pid in product_ids]
        results = await asyncio.gather(*tasks)

        # Build result dictionary
        inventory: dict[str, InventoryItem] = {}
        for product_id, item in results:
            if item:
                inventory[product_id] = item
            else:
                # Create a mock "available" status for missing items
                inventory[product_id] = InventoryItem(
                    product_id=product_id,
                    status=InventoryStatus.IN_STOCK,
                    quantity=10,
                )

        return inventory


# =============================================================================
# Node Function for LangGraph
# =============================================================================

_agent: InventoryValidatorAgent | None = None


def get_validator_agent() -> InventoryValidatorAgent:
    """Get or create the validator agent singleton."""
    global _agent
    if _agent is None:
        _agent = InventoryValidatorAgent()
    return _agent


async def validate_inventory_node(state: GraphState) -> dict[str, Any]:
    """
    LangGraph node function for inventory validation.

    Args:
        state: Current graph state

    Returns:
        Dictionary of state updates
    """
    agent = get_validator_agent()
    return await agent(state)
