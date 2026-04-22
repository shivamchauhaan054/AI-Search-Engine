from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import UpdateOne
from datetime import datetime

from ai_orchestrator_core.adapters.base_adapter import BaseAdapter
from ai_orchestrator_core.schemas.state_schema import Product, ProductCategory, InventoryItem, InventoryStatus
from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

class MongoAdapter(BaseAdapter):
    """
    Adapter for MongoDB (Atlas/Local) using Motor (Async).
    Connects to the same database as the Node.js backend to ensure Single Source of Truth.
    """

    def __init__(self):
        settings = get_settings()
        self.client = AsyncIOMotorClient(
            settings.mongodb_uri,
            tlsAllowInvalidCertificates=True
        )
        self.db = self.client[settings.mongodb_database]
        self.collection = self.db.products
        logger.info(f"MongoDB Adapter initialized. Connected to {settings.mongodb_database}.products")

    def _get_collection(self, merchant_id: str | None):
        """
        Get the appropriate collection for the tenant.
        For MVP, we use a single collection with merchant_id filter to ensure data visibility.
        """
        return self.collection

    def _doc_to_schema(self, doc: dict) -> Product:
        """Convert MongoDB document to Pydantic schema."""
        # Handle _id -> id conversion if needed, though we usually store 'id' explicitly too
        product_id = str(doc.get("id") or doc.get("_id"))
        
        # Safe category conversion
        category_val = doc.get("category", "other")
        try:
            category = ProductCategory(category_val)
        except ValueError:
            category = ProductCategory.OTHER

        return Product(
            id=product_id,
            title=doc.get("title", ""),
            description=doc.get("description", ""),
            price=float(doc.get("price", 0.0)),
            currency=doc.get("currency", "USD"),
            category=category,
            tags=doc.get("tags", []),
            semantic_tags=doc.get("semantic_tags", []),
            image_url=doc.get("image_url", ""),
            images=doc.get("images", []),
            vendor=doc.get("vendor", ""),
        )

    async def get_products(
        self,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
        page: int = 1,
        sort: str | None = None,
        merchant_id: str | None = None,
    ) -> List[Product]:
        """Fetch products from MongoDB with filtering and sorting."""
        collection = self._get_collection(merchant_id)
        filter_query = {}
        
        logger.info(f"get_products called with merchant_id={merchant_id}, limit={limit}")

        # If using default collection, enforce merchant filter if provided
        if merchant_id and collection == self.collection:
            filter_query["merchant_id"] = merchant_id

        if category:
            filter_query["category"] = category

        if query:
            # Simple text search fallback if no Atlas Search index
            # Ideally use $text if indexed, or regex for small datasets
            filter_query["$or"] = [
                {"title": {"$regex": query, "$options": "i"}},
                {"description": {"$regex": query, "$options": "i"}},
                {"tags": {"$in": [query]}}
            ]

        # Sorting
        sort_config = [("created_at", -1)] # Default: Newest first
        if sort == "newest":
            sort_config = [("created_at", -1)]
        elif sort == "price_high":
            sort_config = [("price", -1)]
        elif sort == "price_low":
            sort_config = [("price", 1)]
        elif sort == "popular":
            # If no 'views' field, standard sort. Could use random sample in aggregation if needed.
            sort_config = [("rating", -1), ("reviews_count", -1)]

            # If no 'views' field, standard sort. Could use random sample in aggregation if needed.
            sort_config = [("rating", -1), ("reviews_count", -1)]

        cursor = collection.find(filter_query).sort(sort_config)
        
        # Pagination
        skip = (page - 1) * limit
        cursor = cursor.skip(skip).limit(limit)
        docs = await cursor.to_list(length=limit)
        
        logger.info(f"Query returned {len(docs)} documents.")
        if docs:
             logger.info(f"Sample Doc ID: {docs[0].get('id', 'Unknown')} | Merchant: {docs[0].get('merchant_id', 'Unknown')}")
        
        return [self._doc_to_schema(doc) for doc in docs]

    async def get_product_by_id(self, product_id: str, merchant_id: str | None = None) -> Optional[Product]:
        collection = self._get_collection(merchant_id)
        query = {"id": product_id}
        if merchant_id and collection == self.collection:
            query["merchant_id"] = merchant_id
            
        doc = await collection.find_one(query)
        if not doc:
            # Fallback check for ObjectId if id was stored as _id
            doc = await collection.find_one({"_id": product_id})
            
        return self._doc_to_schema(doc) if doc else None

    async def get_inventory(
        self,
        product_ids: List[str],
    ) -> dict[str, InventoryItem]:
        cursor = self.collection.find({"id": {"$in": product_ids}})
        docs = await cursor.to_list(length=len(product_ids))
        
        inventory = {}
        for doc in docs:
            pid = doc.get("id")
            qty = doc.get("quantity", 0)
            # Check both snake_case (Python) and camelCase (Node)
            in_stock = doc.get("in_stock", doc.get("inStock", True))
            
            status = InventoryStatus.OUT_OF_STOCK
            # If quantity is greater than 0, OR if we strictly trust in_stock flag even if qty is 0 (e.g. digital items)
            # For now, let's stick to qty check but ensure we didn't accidentally save 0 during upload
            if in_stock and (qty > 0):
                status = InventoryStatus.IN_STOCK if qty > 10 else InventoryStatus.LOW_STOCK

            inventory[pid] = InventoryItem(
                product_id=pid,
                status=status,
                quantity=qty,
                price=float(doc.get("price", 0.0))
            )
        return inventory

    async def update_product_tags(
        self,
        product_id: str,
        tags: List[str],
        merchant_id: str | None = None,
    ) -> bool:
        collection = self._get_collection(merchant_id)
        query = {"id": product_id}
        if merchant_id and collection == self.collection:
            query["merchant_id"] = merchant_id

        result = await collection.update_one(
            query,
            {"$set": {"semantic_tags": tags}}
        )
        return result.modified_count > 0

    async def health_check(self) -> bool:
        try:
            # Ping the database
            await self.client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"MongoDB health check failed: {e}")
            return False

    async def bulk_upsert_products(self, products: List[dict]) -> int:
        if not products:
            return 0

        # Prepare bulk write operations
        operations = []
        for p in products:
            # Ensure essential fields
            if "created_at" not in p:
                p["created_at"] = datetime.utcnow()
            p["updated_at"] = datetime.utcnow()
            
            operations.append(
                UpdateOne(
                    {"id": p["id"]},       # Filter by custom ID
                    {"$set": p},           # Update/Insert fields
                    upsert=True
                )
            )

        result = await self.collection.bulk_write(operations)
        # result.upserted_count + result.modified_count gives a rough idea of impact
        logger.info(f"Bulk upsert complete. Matched: {result.matched_count}, Modified: {result.modified_count}, Upserted: {result.upserted_count}")
        if products and "merchant_id" in products[0]:
             logger.info(f"Sample Merchant ID from upload: {products[0]['merchant_id']}")
        return len(products)

    async def get_merchant_for_user(self, user_id: str) -> Optional[dict]:
        """Find the merchant associated with a user ID."""
        return await self.db.merchants.find_one({"user_id": user_id})

    async def delete_all_products(self, merchant_id: str) -> int:
        """Delete all products for a specific merchant."""
        collection = self._get_collection(merchant_id)
        query = {}
        if merchant_id and collection == self.collection:
            query["merchant_id"] = merchant_id
        
        result = await collection.delete_many(query)
        logger.info(f"Deleted {result.deleted_count} products for merchant {merchant_id}")
        return result.deleted_count

    async def count_products(self, merchant_id: str | None = None) -> int:
        """Count total products for a merchant."""
        collection = self._get_collection(merchant_id)
        query = {}
        if merchant_id and collection == self.collection:
            query["merchant_id"] = merchant_id
            
        return await collection.count_documents(query)
