"""
Vector Database Service - Pinecone/OpenSearch Abstraction.

Provides semantic similarity search capabilities for product discovery:
- Index management
- Vector upsert and deletion
- Similarity search with filtering
- Batch operations
"""

from abc import ABC, abstractmethod
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.schemas.state_schema import Product
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)


# =============================================================================
# Abstract Base Class
# =============================================================================


class VectorDBBase(ABC):
    """Abstract base class for vector database implementations."""

    @abstractmethod
    async def upsert(
        self,
        vectors: list[dict[str, Any]],
        namespace: str = "",
    ) -> bool:
        """Upsert vectors into the database."""
        pass

    @abstractmethod
    async def query(
        self,
        vector: list[float],
        top_k: int = 10,
        namespace: str = "",
        filter_dict: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Query for similar vectors."""
        pass

    @abstractmethod
    async def delete(
        self,
        ids: list[str],
        namespace: str = "",
    ) -> bool:
        """Delete vectors by IDs."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the vector database is operational."""
        pass


# =============================================================================
# Pinecone Implementation
# =============================================================================


class PineconeService(VectorDBBase):
    """Pinecone vector database implementation using official SDK."""

    def __init__(self) -> None:
        """Initialize Pinecone client using official SDK."""
        self.settings = get_settings()
        self.api_key = self.settings.pinecone_api_key
        self.index_name = self.settings.pinecone_index_name
        self.environment = self.settings.pinecone_environment or "us-east-1"
        self._index = None
        self._pc = None

        if not self.api_key or not self.api_key.strip():
            logger.warning("Pinecone API key not configured - vector search will be disabled")
            raise RuntimeError("Pinecone API key not configured")

        try:
            # Check for conflicting package first
            try:
                import pinecone_client
                raise ImportError(
                    "pinecone-client package is installed and conflicts with pinecone. "
                    "Please uninstall it: pip uninstall pinecone-client"
                )
            except ImportError:
                pass  # Good, pinecone-client is not installed
            
            # Use official Pinecone SDK
            from pinecone import Pinecone
            self._pc = Pinecone(api_key=self.api_key)
            
            # Get or create index
            self._index = self._pc.Index(self.index_name)
            
            logger.info(
                "Pinecone service initialized with SDK",
                index=self.index_name,
                environment=self.environment,
            )
        except ImportError as e:
            if "pinecone-client" in str(e):
                raise
            logger.error("Pinecone SDK not installed. Install with: pip install pinecone")
            raise RuntimeError("Pinecone SDK not installed") from e
        except Exception as e:
            error_msg = str(e)
            # Check if error is about pinecone-client
            if "pinecone-client" in error_msg.lower():
                logger.error(
                    "Pinecone package conflict detected. "
                    "Please uninstall pinecone-client: pip uninstall pinecone-client"
                )
                raise RuntimeError(
                    "Pinecone package conflict. Uninstall pinecone-client package."
                ) from e
            logger.error(f"Failed to initialize Pinecone: {e}")
            raise RuntimeError(f"Pinecone initialization failed: {e}") from e

    def _get_index(self):
        """Get Pinecone index instance."""
        if self._index is None:
            if self._pc is None:
                raise RuntimeError("Pinecone client not initialized")
            self._index = self._pc.Index(self.index_name)
        return self._index

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def upsert(
        self,
        vectors: list[dict[str, Any]],
        namespace: str = "",
    ) -> bool:
        """
        Upsert vectors into Pinecone using official SDK.

        Args:
            vectors: List of dicts with 'id', 'values', and optional 'metadata'
            namespace: Optional namespace for the vectors

        Returns:
            True if successful
        """
        try:
            index = self._get_index()
            
            # SDK expects vectors in specific format
            upsert_vectors = []
            for vec in vectors:
                upsert_vec = {
                    "id": vec["id"],
                    "values": vec["values"],
                }
                if "metadata" in vec:
                    upsert_vec["metadata"] = vec["metadata"]
                upsert_vectors.append(upsert_vec)
            
            # Use SDK upsert (note: SDK is sync, but we're in async context)
            import asyncio
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: index.upsert(vectors=upsert_vectors, namespace=namespace or None)
            )
            
            logger.info(
                "Vectors upserted to Pinecone",
                count=len(vectors),
                namespace=namespace or "default",
            )
            return True
        except Exception as e:
            logger.error("Pinecone upsert failed", error=str(e))
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def query(
        self,
        vector: list[float],
        top_k: int = 10,
        namespace: str = "",
        filter_dict: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Query Pinecone for similar vectors using official SDK.

        Args:
            vector: Query embedding vector
            top_k: Number of results to return
            namespace: Optional namespace to query
            filter_dict: Optional metadata filters

        Returns:
            List of matches with id, score, and metadata
        """
        try:
            index = self._get_index()
            
            # Use SDK query (note: SDK is sync, but we're in async context)
            import asyncio
            loop = asyncio.get_event_loop()
            
            # Build query parameters
            query_params = {
                "vector": vector,
                "top_k": top_k,
                "include_metadata": True,
            }
            if namespace:
                query_params["namespace"] = namespace
            if filter_dict:
                query_params["filter"] = filter_dict
            
            # Execute query in executor
            result = await loop.run_in_executor(
                None,
                lambda: index.query(**query_params)
            )
            
            # Convert SDK result to our format
            matches = []
            if hasattr(result, "matches"):
                for match in result.matches:
                    matches.append({
                        "id": match.id,
                        "score": match.score,
                        "metadata": match.metadata or {},
                    })
            else:
                # Handle dict response format
                for match in result.get("matches", []):
                    matches.append({
                        "id": match.get("id"),
                        "score": match.get("score", 0.0),
                        "metadata": match.get("metadata", {}),
                    })
            
            logger.info(
                "Pinecone query completed",
                results=len(matches),
                top_k=top_k,
            )
            return matches
        except Exception as e:
            logger.error("Pinecone query failed", error=str(e))
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def delete(
        self,
        ids: list[str],
        namespace: str = "",
    ) -> bool:
        """
        Delete vectors from Pinecone by IDs using official SDK.

        Args:
            ids: List of vector IDs to delete
            namespace: Optional namespace

        Returns:
            True if successful
        """
        try:
            index = self._get_index()
            
            # Use SDK delete (note: SDK is sync, but we're in async context)
            import asyncio
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: index.delete(ids=ids, namespace=namespace or None)
            )
            
            logger.info(
                "Vectors deleted from Pinecone",
                count=len(ids),
                namespace=namespace or "default",
            )
            return True
        except Exception as e:
            logger.error("Pinecone delete failed", error=str(e))
            raise

    async def delete_all(
        self,
        namespace: str = "",
    ) -> bool:
        """
        Delete all vectors from Pinecone namespace.
        Use with caution!
        """
        try:
            index = self._get_index()
            # Pinecone delete_all matches everything in namespace
            import asyncio
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: index.delete(delete_all=True, namespace=namespace or None)
            )
            logger.info("Deleted all vectors from Pinecone", namespace=namespace)
            return True
            logger.info("Deleted all vectors from Pinecone", namespace=namespace)
            return True
        except Exception as e:
            error_msg = str(e)
            if "404" in error_msg and "Namespace not found" in error_msg:
                logger.warning("Pinecone namespace already deleted (404), treating as success", namespace=namespace)
                return True
            
            logger.error("Pinecone delete_all failed", error=str(e))
            raise

    async def health_check(self) -> bool:
        """Check if Pinecone is operational using SDK."""
        try:
            index = self._get_index()
            import asyncio
            loop = asyncio.get_event_loop()
            stats = await loop.run_in_executor(
                None,
                lambda: index.describe_index_stats()
            )
            logger.debug("Pinecone health check passed", stats=str(stats))
            return True
        except Exception as e:
            logger.error("Pinecone health check failed", error=str(e))
            return False

    async def close(self) -> None:
        """Close Pinecone connections."""
        # SDK handles cleanup automatically, but we can reset references
        self._index = None
        self._pc = None


# =============================================================================
# Mock Implementation for Testing
# =============================================================================


class MockVectorDB(VectorDBBase):
    """Mock vector database for testing without external dependencies."""

    def __init__(self) -> None:
        """Initialize mock storage."""
        self._storage: dict[str, dict[str, Any]] = {}
        self._mock_products = self._generate_mock_products()
        logger.info("Mock Vector DB initialized")

    def _generate_mock_products(self) -> list[dict[str, Any]]:
        """Generate mock product data for testing."""
        return [
            {
                "id": "prod_001",
                "values": [0.1] * 768,
                "metadata": {
                    "title": "Elegant Floral Summer Dress",
                    "description": "Perfect for outdoor weddings and garden parties",
                    "price": 129.99,
                    "category": "clothing",
                    "tags": ["floral", "summer", "wedding", "elegant", "garden party"],
                    "rating": 4.8,
                    "sizes": ["S", "M", "L", "8", "10"],
                    "brand": "Adidas" # Mock brand for testing
                },
            },
            {
                "id": "prod_002",
                "values": [0.2] * 768,
                "metadata": {
                    "title": "Classic White Leather Sandals",
                    "description": "Comfortable and stylish for any occasion",
                    "price": 89.99,
                    "category": "footwear",
                    "tags": ["sandals", "white", "leather", "summer", "comfortable", "nike"],
                    "rating": 4.5,
                    "sizes": ["7", "8", "9", "10"],
                    "brand": "Nike"
                },
            },
            {
                "id": "prod_003",
                "values": [0.15] * 768,
                "metadata": {
                    "title": "Pearl Drop Earrings",
                    "description": "Timeless elegance for special occasions",
                    "price": 59.99,
                    "category": "jewelry",
                    "tags": ["pearls", "earrings", "elegant", "wedding", "classic"],
                    "rating": 4.9,
                    "sizes": [],
                    "brand": "Generic"
                },
            },
            {
                "id": "prod_004",
                "values": [0.25] * 768,
                "metadata": {
                    "title": "Bohemian Beach Cover-Up",
                    "description": "Flowy and free-spirited for beach days",
                    "price": 49.99,
                    "category": "clothing",
                    "tags": ["bohemian", "beach", "summer", "cover-up", "casual", "puma"],
                    "rating": 4.2,
                    "sizes": ["One Size", "M", "L"],
                    "brand": "Puma"
                },
            },
            {
                "id": "prod_005",
                "values": [0.12] * 768,
                "metadata": {
                    "title": "Scarlet Evening Gown",
                    "description": "Stunning floor-length gown perfect for weddings and black-tie events.",
                    "price": 299.99,
                    "category": "clothing",
                    "tags": ["wedding guest", "evening wear", "formal", "red", "elegant", "maxi"],
                    "rating": 4.9,
                    "sizes": ["S", "M", "L", "XL"],
                    "brand": "Gucci" 
                },
            },
            {
                "id": "prod_006",
                "values": [0.18] * 768,
                "metadata": {
                    "title": "Navy Blue Cocktail Dress",
                    "description": "Sophisticated mid-length dress for parties and semi-formal occasions.",
                    "price": 149.50,
                    "category": "clothing",
                    "tags": ["cocktail", "party", "wedding", "blue", "midi", "chic"],
                    "rating": 4.7,
                    "sizes": ["4", "6", "8", "10", "12"],
                    "brand": "Zara"
                },
            },
            {
                "id": "prod_007",
                "values": [0.3] * 768,
                "metadata": {
                    "title": "Minimalist Gold Watch",
                    "description": "Sophisticated timepiece for professionals",
                    "price": 199.99,
                    "category": "accessories",
                    "tags": ["watch", "gold", "minimalist", "professional", "elegant"],
                    "rating": 4.7,
                    "sizes": [],
                    "brand": "New Balance" # Mock brand
                },
            },
        ]

    async def upsert(
        self,
        vectors: list[dict[str, Any]],
        namespace: str = "",
    ) -> bool:
        """Store vectors in memory."""
        for vector in vectors:
            key = f"{namespace}:{vector['id']}" if namespace else vector["id"]
            self._storage[key] = vector
        logger.info("Mock upsert completed", count=len(vectors))
        return True

    async def query(
        self,
        vector: list[float],
        top_k: int = 10,
        namespace: str = "",
        filter_dict: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return mock results based on query."""
        # First check if we have synced products in storage
        if self._storage:
            # Use synced products from storage
            results = []
            
            # ITERATE AND FILTER BY NAMESPACE
            # Storage keys are "{namespace}:{id}"
            prefix = f"{namespace}:" if namespace else ""
            
            storage_items = []
            for k, v in self._storage.items():
                if namespace:
                    if k.startswith(prefix):
                        storage_items.append(v)
                else:
                    # If no namespace queried, what is the behavior? 
                    # Usually searching across all? Or just default?
                    # Pinecone requires namespace to search that namespace.
                    # If empty namespace, it searches default (empty) namespace.
                    # So we should only match keys that have NO namespace prefix or match the empty/default behavior.
                    continue # For now, strict isolation.
                    
            # Fallback if specific namespace logic is different, but for this SaaS app we always use namespace
            
            # Simple similarity: use first top_k items
            for i, item in enumerate(storage_items[:top_k]):
                score = 0.95 - (i * 0.05)  # Decreasing scores
                results.append({
                    "id": item.get("id", ""),
                    "score": score,
                    "metadata": item.get("metadata", {}),
                })
            logger.info("Mock query completed (using synced products)", results=len(results))
            return results
        
        # Fallback to pre-defined mock products if no synced products
        results = []
        for i, product in enumerate(self._mock_products[:top_k]):
            score = 0.95 - (i * 0.05)  # Decreasing scores
            results.append({
                "id": product["id"],
                "score": score,
                "metadata": product["metadata"],
            })
        logger.info("Mock query completed (using default mock products)", results=len(results))
        return results

    async def delete(
        self,
        ids: list[str],
        namespace: str = "",
    ) -> bool:
        """Delete from mock storage."""
        for id_ in ids:
            key = f"{namespace}:{id_}" if namespace else id_
            self._storage.pop(key, None)
        logger.info("Mock delete completed", count=len(ids))
        return True

    async def delete_all(self, namespace: str = "") -> bool:
        """Delete all from mock storage for namespace."""
        prefix = f"{namespace}:" if namespace else ""
        keys_to_delete = [k for k in self._storage.keys() if k.startswith(prefix)] if namespace else list(self._storage.keys())
        
        for k in keys_to_delete:
            self._storage.pop(k, None)
            
        logger.info("Mock delete_all completed", count=len(keys_to_delete))
        return True

    async def health_check(self) -> bool:
        """Mock always returns healthy."""
        return True


# =============================================================================
# Vector DB Service Factory
# =============================================================================


class VectorDBService:
    """
    Unified Vector Database Service.

    Provides a consistent interface for vector operations,
    abstracting the underlying implementation (Pinecone, OpenSearch, or Mock).
    """

    def __init__(self, use_mock: bool = False) -> None:
        """
        Initialize the vector DB service.

        Args:
            use_mock: If True, use mock implementation for testing
        """
        self.settings = get_settings()

        if use_mock or not self.settings.pinecone_api_key or not self.settings.pinecone_api_key.strip():
            self._db: VectorDBBase = MockVectorDB()
            self._is_mock = True
            logger.info("Using mock vector DB (Pinecone not configured)")
        else:
            try:
                self._db = PineconeService()
                self._is_mock = False
            except Exception as e:
                logger.warning(f"Failed to initialize Pinecone, falling back to mock: {e}")
                self._db = MockVectorDB()
                self._is_mock = True

        logger.info(
            "VectorDB service initialized",
            implementation="mock" if self._is_mock else "pinecone",
        )

    async def upsert_products(
        self,
        products: list[Product],
        embeddings: list[list[float]],
        namespace: str = "",
    ) -> bool:
        """
        Upsert product embeddings into the vector database.

        Args:
            products: List of Product objects
            embeddings: Corresponding embedding vectors
            namespace: Optional namespace

        Returns:
            True if successful
        """
        vectors = []
        for product, embedding in zip(products, embeddings):
            vectors.append({
                "id": product.id,
                "values": embedding,
                "metadata": {
                    "title": product.title,
                    "description": product.description[:500],  # Truncate for metadata
                    "price": product.price,
                    "category": product.category.value,
                    "tags": product.tags + product.semantic_tags,
                },
            })

        return await self._db.upsert(vectors, namespace)

    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        namespace: str = "",
        category_filter: str | None = None,
        price_range: tuple[float, float] | None = None,
        additional_filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for similar products.

        Args:
            query_embedding: Query vector
            top_k: Number of results
            namespace: Optional namespace
            category_filter: Filter by category
            price_range: Filter by price range (min, max)
            additional_filters: Extra metadata filters (e.g. tags, brand)

        Returns:
            List of matching products with scores
        """
        filter_dict: dict[str, Any] = {}

        if category_filter:
            filter_dict["category"] = {"$eq": category_filter}
        
        if price_range:
            filter_dict["price"] = {
                "$gte": price_range[0],
                "$lte": price_range[1],
            }

        if additional_filters:
            # Simple merge (keys from additional_filters override if collision, which shouldn't happen by design)
            filter_dict.update(additional_filters)

        return await self._db.query(
            query_embedding,
            top_k=top_k,
            namespace=namespace,
            filter_dict=filter_dict or None,
        )

    async def delete_products(
        self,
        product_ids: list[str],
        namespace: str = "",
    ) -> bool:
        """Delete products from the vector database."""
        return await self._db.delete(product_ids, namespace)

    async def delete_all(self, namespace: str = "") -> bool:
        """Delete ALL products from the vector database for a namespace."""
        if hasattr(self._db, 'delete_all'):
             # If using Mock or updated interface has it
             try:
                 return await self._db.delete_all(namespace)
             except AttributeError:
                 # Fallback if specific impl doesn't support it yet
                  pass
        
        # If specific impl logic missing from interface, try-catch or rely on specific call
        if isinstance(self._db, PineconeService) or hasattr(self._db, "delete_all"):
             return await self._db.delete_all(namespace)
        return False

    async def health_check(self) -> bool:
        """Check vector database health."""
        return await self._db.health_check()

    @property
    def is_mock(self) -> bool:
        """Check if using mock implementation."""
        return self._is_mock


# =============================================================================
# Singleton Instance
# =============================================================================

_vector_db_service: VectorDBService | None = None


def get_vector_db_service(use_mock: bool = False) -> VectorDBService:
    """Get or create the vector DB service singleton."""
    global _vector_db_service
    if _vector_db_service is None:
        _vector_db_service = VectorDBService(use_mock=use_mock)
    return _vector_db_service
