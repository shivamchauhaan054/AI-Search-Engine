"""
Unified Adapter - Generic REST API Client.

Connects to custom e-commerce platforms using REST APIs.
Designed for W2 and other platforms that don't have GraphQL.
"""

from datetime import datetime
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ai_orchestrator_core.adapters.base_adapter import BaseAdapter
from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.schemas.state_schema import (
    InventoryItem,
    InventoryStatus,
    Product,
    ProductCategory,
)
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)


class UnifiedAdapter(BaseAdapter):
    """
    Generic REST API adapter for custom e-commerce platforms.

    Uses configurable endpoints to work with various REST APIs.
    Designed to be flexible and work with W2, WooCommerce, or custom backends.
    """

    def __init__(self) -> None:
        """Initialize the unified adapter with configuration."""
        self.settings = get_settings()
        self.base_url = self.settings.unified_api_base_url.rstrip("/")
        self.api_key = self.settings.unified_api_key

        self._client: httpx.AsyncClient | None = None

        # Configurable endpoint mappings for ECommerce backend
        self.endpoints = {
            "products": "/api/products",
            "product": "/api/products/{id}",
            "inventory": "/api/inventory",
            "tags": "/api/products/{id}/tags",
        }

        logger.info(
            "Unified Adapter initialized",
            base_url=self.base_url,
        )

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=30.0,
                http2=False,  # Disable HTTP/2 to avoid LocalProtocolError
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
            )
        return self._client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[Any]:
        """Execute an HTTP request."""
        client = await self._get_client()

        response = await client.request(
            method=method,
            url=endpoint,
            params=params,
            json=json_data,
        )
        response.raise_for_status()

        return response.json()

    def _parse_product(self, data: dict[str, Any]) -> Product:
        """Parse API response into Product model."""
        # Map category string to enum
        category_str = data.get("category", "").lower()
        category = self._map_category(category_str)

        # Parse dates
        created_at = None
        if created := data.get("createdAt") or data.get("created_at"):
            try:
                created_at = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        updated_at = None
        if updated := data.get("updatedAt") or data.get("updated_at"):
            try:
                updated_at = datetime.fromisoformat(str(updated).replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        # Handle images array - ECommerce backend uses { public_id, url } objects
        images_list = []
        if images := data.get("images"):
            if isinstance(images, list):
                for img in images:
                    if isinstance(img, dict):
                        images_list.append(img.get("url", img.get("image_url", "")))
                    elif isinstance(img, str):
                        images_list.append(img)
            elif isinstance(images, str):
                images_list.append(images)

        # Get first image URL for image_url field
        image_url = images_list[0] if images_list else data.get("image_url", None)

        return Product(
            id=str(data.get("_id", data.get("id", ""))),
            title=data.get("name", data.get("title", "")),
            description=data.get("description", ""),
            price=float(data.get("price", data.get("discountPrice", 0))),
            currency=data.get("currency", "USD"),
            category=category,
            tags=data.get("tags", []),
            semantic_tags=data.get("aiTags", data.get("semantic_tags", [])),
            image_url=image_url,
            images=images_list,
            url=None,
            vendor=data.get("brand", data.get("vendor", None)),
            sku=data.get("sku"),
            variants=data.get("variants", []),
            metadata=data.get("metadata", {}),
            created_at=created_at,
            updated_at=updated_at,
        )

    def _map_category(self, category_str: str) -> ProductCategory:
        """Map API category string to ProductCategory enum."""
        category_mapping = {
            "clothing": ProductCategory.CLOTHING,
            "apparel": ProductCategory.CLOTHING,
            "clothes": ProductCategory.CLOTHING,
            "footwear": ProductCategory.FOOTWEAR,
            "shoes": ProductCategory.FOOTWEAR,
            "jewelry": ProductCategory.JEWELRY,
            "jewellery": ProductCategory.JEWELRY,
            "accessories": ProductCategory.ACCESSORIES,
            "electronics": ProductCategory.ELECTRONICS,
            "beauty": ProductCategory.BEAUTY,
            "cosmetics": ProductCategory.BEAUTY,
            "home": ProductCategory.HOME_DECOR,
            "home_decor": ProductCategory.HOME_DECOR,
            "decor": ProductCategory.HOME_DECOR,
        }

        return category_mapping.get(category_str, ProductCategory.OTHER)

    async def get_products(
        self,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
        page: int = 1,
    ) -> list[Product]:
        """Fetch products from the API."""
        params: dict[str, Any] = {"limit": limit, "page": page}
        if query:
            params["q"] = query  # ECommerce backend uses 'q' parameter
        # if category:
        #     params["category"] = category

        try:
            data = await self._request(
                "GET",
                self.endpoints["products"],
                params=params,
            )

            # Handle ECommerce backend response format: { success: true, products: [...] }
            if isinstance(data, list):
                product_list = data
            elif isinstance(data, dict):
                product_list = data.get("products", data.get("data", data.get("items", [])))
            else:
                product_list = []

            products = [self._parse_product(item) for item in product_list]
            logger.info("Fetched products", count=len(products))
            return products

        except Exception as e:
            logger.error("Failed to fetch products", error=str(e))
            raise

    async def get_product_by_id(self, product_id: str) -> Product | None:
        """Fetch a single product by ID."""
        endpoint = self.endpoints["product"].format(id=product_id)

        try:
            data = await self._request("GET", endpoint)

            if isinstance(data, dict):
                # Handle wrapped response
                product_data = data.get("product", data.get("data", data))
                return self._parse_product(product_data)

            return None

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch product",
                product_id=product_id,
                error=str(e),
            )
            return None

    async def get_inventory(
        self,
        product_ids: list[str],
    ) -> dict[str, InventoryItem]:
        """Fetch inventory status for products."""
        try:
            data = await self._request(
                "GET",
                self.endpoints["inventory"],
                params={"product_ids": ",".join(product_ids)},
            )

            # Handle ECommerce backend response format: { success: true, inventory: [...] or data: {...} }
            if isinstance(data, dict):
                # Check if data has 'data' key with dict mapping
                if "data" in data and isinstance(data["data"], dict):
                    inventory_dict = data["data"]
                else:
                    inventory_list = data.get("inventory", data.get("data", []))
                    # Convert list to dict if needed
                    inventory_dict = {}
                    if isinstance(inventory_list, list):
                        for item in inventory_list:
                            product_id = str(item.get("product_id", item.get("id", "")))
                            inventory_dict[product_id] = item
            else:
                inventory_dict = {}

            inventory: dict[str, InventoryItem] = {}

            for product_id, item in inventory_dict.items():
                if isinstance(item, dict):
                    quantity = int(item.get("quantity", item.get("stock", 0)))

                    # Determine status
                    status_str = item.get("status", "").lower()
                    if status_str == "out_of_stock" or quantity == 0:
                        status = InventoryStatus.OUT_OF_STOCK
                    elif status_str == "low_stock" or quantity < 10:
                        status = InventoryStatus.LOW_STOCK
                    elif status_str == "preorder":
                        status = InventoryStatus.PREORDER
                    else:
                        status = InventoryStatus.IN_STOCK

                    inventory[product_id] = InventoryItem(
                        product_id=product_id,
                        status=status,
                        quantity=quantity,
                        price=float(item.get("price", 0)) if item.get("price") else None,
                        sale_price=float(item.get("sale_price", 0)) if item.get("sale_price") else None,
                    )

            logger.info("Fetched inventory", count=len(inventory))
            return inventory

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                # Some products might not exist (e.g., from mock vector DB)
                logger.debug("Inventory endpoint returned 404, some products may not exist")
                return {}
            logger.error("Failed to fetch inventory", error=str(e), status_code=e.response.status_code)
            return {}
        except Exception as e:
            logger.error("Failed to fetch inventory", error=str(e))
            # Return empty inventory on error
            return {}

    async def update_product_tags(
        self,
        product_id: str,
        tags: list[str],
    ) -> bool:
        """Update product tags via API."""
        endpoint = self.endpoints["tags"].format(id=product_id)

        try:
            await self._request(
                "PUT",
                endpoint,
                json_data={"tags": tags},
            )
            logger.info(
                "Updated product tags",
                product_id=product_id,
                tag_count=len(tags),
            )
            return True

        except Exception as e:
            logger.error(
                "Failed to update product tags",
                product_id=product_id,
                error=str(e),
            )
            return False

    async def health_check(self) -> bool:
        """Check API connectivity."""
        try:
            # Try a simple request
            await self._request("GET", self.endpoints["products"], params={"limit": 1})
            return True
        except Exception as e:
            logger.error("Health check failed", error=str(e))
            return False

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
