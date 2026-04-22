from typing import List, Optional
from sqlalchemy import select, update, func
from sqlalchemy.dialects.sqlite import insert

from ai_orchestrator_core.adapters.base_adapter import BaseAdapter
from ai_orchestrator_core.models.sql_models import ProductModel
from ai_orchestrator_core.schemas.state_schema import Product, ProductCategory, InventoryItem, InventoryStatus
from ai_orchestrator_core.services.db_service import AsyncSessionLocal
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

class SQLiteAdapter(BaseAdapter):
    """
    Adapter for local SQLite database using SQLAlchemy.
    """

    def __init__(self):
        logger.info("SQLite Adapter initialized")

    def _model_to_schema(self, model: ProductModel) -> Product:
        """Convert SQLAlchemy model to Pydantic schema."""
        return Product(
            id=model.id,
            title=model.title,
            description=model.description or "",
            price=model.price,
            currency=model.currency,
            category=ProductCategory(model.category) if model.category in [c.value for c in ProductCategory] else ProductCategory.OTHER,
            tags=model.tags or [],
            semantic_tags=model.semantic_tags or [],
            image_url=model.image_url,
            images=model.images or [],
            vendor=model.vendor,
        )

    async def get_products(
        self,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
        sort: str | None = None,
    ) -> List[Product]:
        async with AsyncSessionLocal() as session:
            stmt = select(ProductModel)
            
            if category:
                stmt = stmt.where(ProductModel.category == category)
            
            if query:
                # Basic case-insensitive partial match
                stmt = stmt.where(ProductModel.title.ilike(f"%{query}%"))

            # Sorting Logic
            if sort == "newest":
                stmt = stmt.order_by(ProductModel.created_at.desc())
            elif sort == "price_high":
                stmt = stmt.order_by(ProductModel.price.desc())
            elif sort == "price_low":
                stmt = stmt.order_by(ProductModel.price.asc())
            elif sort == "popular":
                # For now, approximate popular with random to show variety
                # Later use views/sales
                stmt = stmt.order_by(func.random())
            else:
                # Default sort
                stmt = stmt.order_by(ProductModel.created_at.desc())

            stmt = stmt.limit(limit)
            result = await session.execute(stmt)
            models = result.scalars().all()
            
            return [self._model_to_schema(m) for m in models]

    async def get_product_by_id(self, product_id: str) -> Optional[Product]:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(ProductModel).where(ProductModel.id == product_id))
            model = result.scalar_one_or_none()
            return self._model_to_schema(model) if model else None

    async def get_inventory(
        self,
        product_ids: List[str],
    ) -> dict[str, InventoryItem]:
        async with AsyncSessionLocal() as session:
            stmt = select(ProductModel).where(ProductModel.id.in_(product_ids))
            result = await session.execute(stmt)
            models = result.scalars().all()
            
            inventory = {}
            for m in models:
                status = InventoryStatus.IN_STOCK if m.in_stock and m.quantity > 0 else InventoryStatus.OUT_OF_STOCK
                if m.in_stock and m.quantity < 10:
                    status = InventoryStatus.LOW_STOCK
                
                inventory[m.id] = InventoryItem(
                    product_id=m.id,
                    status=status,
                    quantity=m.quantity,
                    price=m.price
                )
            return inventory

    async def update_product_tags(
        self,
        product_id: str,
        tags: List[str],
    ) -> bool:
        async with AsyncSessionLocal() as session:
            try:
                stmt = update(ProductModel).where(ProductModel.id == product_id).values(semantic_tags=tags)
                await session.execute(stmt)
                await session.commit()
                return True
            except Exception as e:
                logger.error(f"Failed to update tags for {product_id}: {e}")
                return False

    async def health_check(self) -> bool:
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(select(1))
            return True
        except Exception:
            return False

    async def bulk_upsert_products(self, products: List[dict]) -> int:
        """
        Upsert multiple products.
        """
        if not products:
            return 0
            
        async with AsyncSessionLocal() as session:
            count = 0
            for p_data in products:
                stmt = insert(ProductModel).values(**p_data)
                # On conflict do update
                stmt = stmt.on_conflict_do_update(
                    index_elements=['id'],
                    set_=p_data
                )
                await session.execute(stmt)
                count += 1
            
            await session.commit()
            return count
