"""
Shopify Adapter - GraphQL API Client.

Connects to Shopify Admin API using GraphQL for:
- Product data retrieval
- Inventory management
- Tag updates for semantic enrichment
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


# =============================================================================
# GraphQL Queries
# =============================================================================

PRODUCTS_QUERY = """
query GetProducts($first: Int!, $query: String) {
  products(first: $first, query: $query) {
    edges {
      node {
        id
        title
        description
        vendor
        productType
        tags
        priceRangeV2 {
          minVariantPrice {
            amount
            currencyCode
          }
        }
        images(first: 5) {
          edges {
            node {
              url
            }
          }
        }
        variants(first: 10) {
          edges {
            node {
              id
              title
              price
              sku
              inventoryQuantity
            }
          }
        }
        createdAt
        updatedAt
      }
    }
  }
}
"""

PRODUCT_BY_ID_QUERY = """
query GetProduct($id: ID!) {
  product(id: $id) {
    id
    title
    description
    vendor
    productType
    tags
    priceRangeV2 {
      minVariantPrice {
        amount
        currencyCode
      }
    }
    images(first: 5) {
      edges {
        node {
          url
        }
      }
    }
    variants(first: 10) {
      edges {
        node {
          id
          title
          price
          sku
          inventoryQuantity
        }
      }
    }
    createdAt
    updatedAt
  }
}
"""

INVENTORY_QUERY = """
query GetInventory($ids: [ID!]!) {
  nodes(ids: $ids) {
    ... on Product {
      id
      variants(first: 10) {
        edges {
          node {
            id
            price
            inventoryQuantity
            availableForSale
          }
        }
      }
    }
  }
}
"""

UPDATE_TAGS_MUTATION = """
mutation UpdateProductTags($input: ProductInput!) {
  productUpdate(input: $input) {
    product {
      id
      tags
    }
    userErrors {
      field
      message
    }
  }
}
"""


class ShopifyAdapter(BaseAdapter):
    """
    Shopify Admin API adapter using GraphQL.

    Connects to Shopify stores for product and inventory operations.
    """

    def __init__(self) -> None:
        """Initialize Shopify adapter with configuration."""
        self.settings = get_settings()
        self.store_domain = self.settings.shopify_store_domain
        self.api_token = self.settings.shopify_admin_api_token
        self.api_version = self.settings.shopify_api_version

        self.graphql_url = (
            f"https://{self.store_domain}/admin/api/{self.api_version}/graphql.json"
        )

        self._client: httpx.AsyncClient | None = None
        logger.info(
            "Shopify Adapter initialized",
            store=self.store_domain,
            api_version=self.api_version,
        )

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers={
                    "X-Shopify-Access-Token": self.api_token,
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self._client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _execute_graphql(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a GraphQL query/mutation."""
        client = await self._get_client()

        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        response = await client.post(self.graphql_url, json=payload)
        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            error_messages = [e.get("message", str(e)) for e in data["errors"]]
            raise Exception(f"GraphQL errors: {', '.join(error_messages)}")

        return data.get("data", {})

    def _parse_product(self, node: dict[str, Any]) -> Product:
        """Parse Shopify product node into Product model."""
        # Extract price
        price_data = node.get("priceRangeV2", {}).get("minVariantPrice", {})
        price = float(price_data.get("amount", 0))
        currency = price_data.get("currencyCode", "USD")

        # Extract images
        images = [
            edge["node"]["url"]
            for edge in node.get("images", {}).get("edges", [])
        ]

        # Extract variants
        variants = [
            {
                "id": edge["node"]["id"],
                "title": edge["node"]["title"],
                "price": float(edge["node"]["price"]),
                "sku": edge["node"]["sku"],
                "inventory_quantity": edge["node"].get("inventoryQuantity", 0),
            }
            for edge in node.get("variants", {}).get("edges", [])
        ]

        # Map product type to category
        product_type = node.get("productType", "").lower()
        category = self._map_category(product_type)

        # Extract GID suffix for clean ID
        shopify_id = node.get("id", "")
        clean_id = shopify_id.split("/")[-1] if "/" in shopify_id else shopify_id

        return Product(
            id=clean_id,
            title=node.get("title", ""),
            description=node.get("description", ""),
            price=price,
            currency=currency,
            category=category,
            tags=node.get("tags", []),
            image_url=images[0] if images else None,
            images=images,
            vendor=node.get("vendor"),
            variants=variants,
            created_at=datetime.fromisoformat(node["createdAt"].replace("Z", "+00:00"))
            if node.get("createdAt")
            else None,
            updated_at=datetime.fromisoformat(node["updatedAt"].replace("Z", "+00:00"))
            if node.get("updatedAt")
            else None,
        )

    def _map_category(self, product_type: str) -> ProductCategory:
        """Map Shopify product type to our category enum."""
        type_mapping = {
            "dress": ProductCategory.CLOTHING,
            "shirt": ProductCategory.CLOTHING,
            "pants": ProductCategory.CLOTHING,
            "shoes": ProductCategory.FOOTWEAR,
            "boots": ProductCategory.FOOTWEAR,
            "sandals": ProductCategory.FOOTWEAR,
            "ring": ProductCategory.JEWELRY,
            "necklace": ProductCategory.JEWELRY,
            "earrings": ProductCategory.JEWELRY,
            "bag": ProductCategory.ACCESSORIES,
            "watch": ProductCategory.ACCESSORIES,
            "belt": ProductCategory.ACCESSORIES,
            "electronics": ProductCategory.ELECTRONICS,
            "beauty": ProductCategory.BEAUTY,
            "cosmetics": ProductCategory.BEAUTY,
            "home": ProductCategory.HOME_DECOR,
            "decor": ProductCategory.HOME_DECOR,
        }

        for key, category in type_mapping.items():
            if key in product_type:
                return category

        return ProductCategory.OTHER

    async def get_products(
        self,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> list[Product]:
        """Fetch products from Shopify."""
        search_query = query
        if category:
            if search_query:
                search_query = f"{search_query} AND product_type:{category}"
            else:
                search_query = f"product_type:{category}"

        variables = {"first": min(limit, 100)}
        if search_query:
            variables["query"] = search_query

        try:
            data = await self._execute_graphql(PRODUCTS_QUERY, variables)
            edges = data.get("products", {}).get("edges", [])

            products = [self._parse_product(edge["node"]) for edge in edges]
            logger.info("Fetched products from Shopify", count=len(products))
            return products

        except Exception as e:
            logger.error("Failed to fetch products from Shopify", error=str(e))
            raise

    async def get_product_by_id(self, product_id: str) -> Product | None:
        """Fetch a single product by ID."""
        # Convert to Shopify GID format if needed
        if not product_id.startswith("gid://"):
            shopify_id = f"gid://shopify/Product/{product_id}"
        else:
            shopify_id = product_id

        try:
            data = await self._execute_graphql(
                PRODUCT_BY_ID_QUERY,
                {"id": shopify_id},
            )

            product_data = data.get("product")
            if not product_data:
                return None

            return self._parse_product(product_data)

        except Exception as e:
            logger.error(
                "Failed to fetch product from Shopify",
                product_id=product_id,
                error=str(e),
            )
            return None

    async def get_inventory(
        self,
        product_ids: list[str],
    ) -> dict[str, InventoryItem]:
        """Fetch real-time inventory for products."""
        # Convert to Shopify GID format
        shopify_ids = [
            f"gid://shopify/Product/{pid}" if not pid.startswith("gid://") else pid
            for pid in product_ids
        ]

        try:
            data = await self._execute_graphql(INVENTORY_QUERY, {"ids": shopify_ids})
            nodes = data.get("nodes", [])

            inventory: dict[str, InventoryItem] = {}

            for node in nodes:
                if not node:
                    continue

                # Extract product ID
                product_id = node.get("id", "").split("/")[-1]

                # Calculate total inventory across variants
                variants = node.get("variants", {}).get("edges", [])
                total_quantity = sum(
                    edge["node"].get("inventoryQuantity", 0) for edge in variants
                )
                any_available = any(
                    edge["node"].get("availableForSale", False) for edge in variants
                )

                # Get price from first variant
                first_variant = variants[0]["node"] if variants else {}
                price = float(first_variant.get("price", 0))

                # Determine status
                if total_quantity > 10:
                    status = InventoryStatus.IN_STOCK
                elif total_quantity > 0:
                    status = InventoryStatus.LOW_STOCK
                else:
                    status = InventoryStatus.OUT_OF_STOCK

                inventory[product_id] = InventoryItem(
                    product_id=product_id,
                    status=status,
                    quantity=total_quantity,
                    price=price,
                )

            logger.info("Fetched inventory from Shopify", count=len(inventory))
            return inventory

        except Exception as e:
            logger.error("Failed to fetch inventory from Shopify", error=str(e))
            raise

    async def update_product_tags(
        self,
        product_id: str,
        tags: list[str],
    ) -> bool:
        """Update product tags in Shopify."""
        # Convert to Shopify GID format
        shopify_id = (
            f"gid://shopify/Product/{product_id}"
            if not product_id.startswith("gid://")
            else product_id
        )

        try:
            data = await self._execute_graphql(
                UPDATE_TAGS_MUTATION,
                {"input": {"id": shopify_id, "tags": tags}},
            )

            user_errors = data.get("productUpdate", {}).get("userErrors", [])
            if user_errors:
                error_messages = [e.get("message", str(e)) for e in user_errors]
                logger.warning(
                    "Shopify tag update had errors",
                    errors=error_messages,
                )
                return False

            logger.info(
                "Updated product tags in Shopify",
                product_id=product_id,
                tag_count=len(tags),
            )
            return True

        except Exception as e:
            logger.error(
                "Failed to update product tags in Shopify",
                product_id=product_id,
                error=str(e),
            )
            return False

    async def health_check(self) -> bool:
        """Check Shopify API connectivity."""
        try:
            # Simple query to test connectivity
            await self._execute_graphql("{ shop { name } }")
            return True
        except Exception as e:
            logger.error("Shopify health check failed", error=str(e))
            return False

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
