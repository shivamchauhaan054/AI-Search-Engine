"""
Base Adapter - Abstract E-commerce Platform Connector.

Defines the interface that all e-commerce platform adapters must implement.
Provides a factory function to get the appropriate adapter based on configuration.
"""

from abc import ABC, abstractmethod
from typing import Any

from ai_orchestrator_core.schemas.state_schema import (
    InventoryItem,
    InventoryStatus,
    Product,
    ProductCategory,
)
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)


class BaseAdapter(ABC):
    """
    Abstract base class for e-commerce platform adapters.

    All platform-specific adapters (Shopify, W2, Custom) must
    implement this interface.
    """

    @abstractmethod
    async def get_products(
        self,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
        merchant_id: str | None = None,
    ) -> list[Product]:
        """
        Fetch products from the platform.

        Args:
            query: Optional search query
            category: Optional category filter
            limit: Maximum number of products
            merchant_id: Optional merchant ID for multi-tenancy

        Returns:
            List of Product objects
        """
        pass

    @abstractmethod
    async def get_product_by_id(self, product_id: str, merchant_id: str | None = None) -> Product | None:
        """
        Fetch a single product by ID.

        Args:
            product_id: Platform-specific product identifier
            merchant_id: Optional merchant ID for multi-tenancy

        Returns:
            Product object or None if not found
        """
        pass

    @abstractmethod
    async def get_inventory(
        self,
        product_ids: list[str],
    ) -> dict[str, InventoryItem]:
        """
        Fetch real-time inventory status for products.

        Args:
            product_ids: List of product IDs

        Returns:
            Dictionary mapping product IDs to InventoryItem
        """
        pass

    @abstractmethod
    async def update_product_tags(
        self,
        product_id: str,
        tags: list[str],
        merchant_id: str | None = None,
    ) -> bool:
        """
        Update product tags (for semantic enrichment).

        Args:
            product_id: Product identifier
            tags: New tags to set
            merchant_id: Optional merchant ID for multi-tenancy

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the adapter connection is healthy."""
        pass

    @abstractmethod
    async def bulk_upsert_products(self, products: list[dict]) -> int:
        """
        Bulk upsert products.
        
        Args:
            products: List of product dictionaries
            
        Returns:
            Number of products upserted
        """
        pass

    @abstractmethod
    async def count_products(self, merchant_id: str | None = None) -> int:
        """
        Count total products.

        Args:
            merchant_id: Optional merchant ID for multi-tenancy

        Returns:
            Total count of products
        """
        pass


class MockAdapter(BaseAdapter):
    """
    Mock adapter for testing without external dependencies.

    Returns pre-defined mock data for all operations.
    """

    def __init__(self) -> None:
        """Initialize mock adapter with sample data."""
        self._products = self._generate_mock_products()
        logger.info("Mock Adapter initialized")

    def _generate_mock_products(self) -> dict[str, Product]:
        """Generate mock product data."""
        products = [
            Product(
                id="prod_001",
                title="Elegant Floral Summer Dress",
                description="Perfect for outdoor weddings and garden parties. Light, breathable fabric with a beautiful floral pattern.",
                price=129.99,
                category=ProductCategory.CLOTHING,
                tags=["floral", "summer", "wedding", "elegant", "garden party"],
                semantic_tags=["outdoor event", "warm weather", "feminine"],
                image_url="https://example.com/images/dress-001.jpg",
                vendor="Summer Collection",
            ),
            Product(
                id="prod_002",
                title="Classic White Leather Sandals",
                description="Comfortable and stylish sandals for any summer occasion.",
                price=89.99,
                category=ProductCategory.FOOTWEAR,
                tags=["sandals", "white", "leather", "summer", "comfortable"],
                semantic_tags=["beach", "casual", "vacation"],
                image_url="https://example.com/images/sandals-002.jpg",
                vendor="Comfort Footwear",
            ),
            Product(
                id="prod_003",
                title="Pearl Drop Earrings",
                description="Timeless elegance for special occasions. Genuine freshwater pearls.",
                price=59.99,
                category=ProductCategory.JEWELRY,
                tags=["pearls", "earrings", "elegant", "wedding", "classic"],
                semantic_tags=["bridal", "sophisticated", "gift"],
                image_url="https://example.com/images/earrings-003.jpg",
                vendor="Pearl Elegance",
            ),
            Product(
                id="prod_004",
                title="Bohemian Beach Cover-Up",
                description="Flowy and free-spirited cover-up for beach days and poolside lounging.",
                price=49.99,
                category=ProductCategory.CLOTHING,
                tags=["bohemian", "beach", "summer", "cover-up", "casual"],
                semantic_tags=["vacation", "resort", "tropical"],
                image_url="https://example.com/images/coverup-004.jpg",
                vendor="Beach Vibes",
            ),
            Product(
                id="prod_005",
                title="Minimalist Gold Watch",
                description="Sophisticated timepiece for the modern professional.",
                price=199.99,
                category=ProductCategory.ACCESSORIES,
                tags=["watch", "gold", "minimalist", "professional", "elegant"],
                semantic_tags=["business", "luxury", "everyday"],
                image_url="https://example.com/images/watch-005.jpg",
                vendor="Time Craft",
            ),
            Product(
                id="prod_006",
                title="Linen Blazer - Navy",
                description="Lightweight linen blazer perfect for summer events and smart casual occasions.",
                price=159.99,
                category=ProductCategory.CLOTHING,
                tags=["blazer", "linen", "navy", "summer", "smart casual"],
                semantic_tags=["wedding guest", "business casual", "outdoor event"],
                image_url="https://example.com/images/blazer-006.jpg",
                vendor="Professional Style",
            ),
            Product(
                id="prod_007",
                title="Straw Tote Bag",
                description="Handwoven straw tote, perfect for beach days or farmers market trips.",
                price=45.99,
                category=ProductCategory.ACCESSORIES,
                tags=["tote", "straw", "beach", "summer", "handwoven"],
                semantic_tags=["eco-friendly", "vacation", "casual"],
                image_url="https://example.com/images/tote-007.jpg",
                vendor="Natural Crafts",
            ),
            Product(
                id="prod_008",
                title="Silk Scarf - Tropical Print",
                description="Luxurious silk scarf with vibrant tropical pattern.",
                price=79.99,
                category=ProductCategory.ACCESSORIES,
                tags=["scarf", "silk", "tropical", "colorful", "luxury"],
                semantic_tags=["statement piece", "gift", "versatile"],
                image_url="https://example.com/images/scarf-008.jpg",
                vendor="Silk & Style",
            ),
        ]
        return {p.id: p for p in products}

    async def get_products(
        self,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> list[Product]:
        """Return mock products with optional filtering."""
        products = list(self._products.values())

        if category:
            products = [p for p in products if p.category.value == category.lower()]

        if query:
            query_lower = query.lower()
            products = [
                p for p in products
                if query_lower in p.title.lower()
                or query_lower in p.description.lower()
                or any(query_lower in tag for tag in p.tags)
            ]

        return products[:limit]

    async def get_product_by_id(self, product_id: str) -> Product | None:
        """Return mock product by ID."""
        return self._products.get(product_id)

    async def get_inventory(
        self,
        product_ids: list[str],
    ) -> dict[str, InventoryItem]:
        """Return mock inventory status."""
        inventory = {}
        for pid in product_ids:
            product = self._products.get(pid)
            if product:
                # Mock inventory with varying quantities
                quantity = hash(pid) % 50 + 5  # 5-54 units
                inventory[pid] = InventoryItem(
                    product_id=pid,
                    status=InventoryStatus.IN_STOCK if quantity > 10 else InventoryStatus.LOW_STOCK,
                    quantity=quantity,
                    price=product.price,
                )
        return inventory

    async def update_product_tags(
        self,
        product_id: str,
        tags: list[str],
    ) -> bool:
        """Update mock product tags."""
        if product_id in self._products:
            self._products[product_id].semantic_tags = tags
            return True
        return False

    async def health_check(self) -> bool:
        """Mock always returns healthy."""
        return True


# =============================================================================
# Adapter Factory
# =============================================================================

_adapter: BaseAdapter | None = None


def get_adapter() -> BaseAdapter:
    """
    Get the appropriate adapter based on configuration.

    Returns a singleton instance of the configured adapter.
    """
    global _adapter

    if _adapter is not None:
        return _adapter

    from ai_orchestrator_core.config.settings import get_settings
    settings = get_settings()

    # Determine which adapter to use based on configuration
    # Prioritize Unified adapter (ECommerce backend) if base URL is set
    # Check for placeholder values (like "your-store.myshopify.com")
    has_shopify = (
        settings.shopify_store_domain and 
        settings.shopify_store_domain.strip() and
        not settings.shopify_store_domain.startswith('your-') and
        settings.shopify_admin_api_token and
        settings.shopify_admin_api_token.strip() and
        not settings.shopify_admin_api_token.startswith('your_')
    )
    
    has_unified = (
        settings.unified_api_base_url and 
        settings.unified_api_base_url.strip()
    )
    
    has_mongo = (
        settings.mongodb_uri and
        settings.mongodb_uri.strip()
    )

    if has_unified:
        from ai_orchestrator_core.adapters.unified_adapter import UnifiedAdapter
        _adapter = UnifiedAdapter()
        logger.info("Using Unified adapter", base_url=settings.unified_api_base_url)
    elif has_mongo:
        from ai_orchestrator_core.adapters.mongodb_adapter import MongoAdapter
        _adapter = MongoAdapter()
        logger.info("Using MongoDB adapter", database=settings.mongodb_database)
    elif has_shopify:
        from ai_orchestrator_core.adapters.shopify_adapter import ShopifyAdapter
        _adapter = ShopifyAdapter()
        logger.info("Using Shopify adapter")
    else:
        # Default to SQLite Adapter
        from ai_orchestrator_core.adapters.sqlite_adapter import SQLiteAdapter
        _adapter = SQLiteAdapter()
        logger.info("Using SQLite adapter (Default)")

    return _adapter
