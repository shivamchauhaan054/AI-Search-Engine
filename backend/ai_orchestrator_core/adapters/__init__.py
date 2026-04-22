"""Adapters module for e-commerce platform connectors."""

from ai_orchestrator_core.adapters.base_adapter import (
    BaseAdapter,
    get_adapter,
)
from ai_orchestrator_core.adapters.shopify_adapter import ShopifyAdapter
from ai_orchestrator_core.adapters.unified_adapter import UnifiedAdapter

__all__ = [
    "BaseAdapter",
    "ShopifyAdapter",
    "UnifiedAdapter",
    "get_adapter",
]
