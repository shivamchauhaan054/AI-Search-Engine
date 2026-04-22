"""
Cache Service - Redis Caching Layer.

Provides aggressive caching for:
- Semantic query results
- Product metadata
- Inventory status
- LLM responses

Designed to help meet the <400ms latency target.
"""

import hashlib
import json
from datetime import timedelta
from typing import Any, TypeVar

import redis.asyncio as redis
from tenacity import retry, stop_after_attempt, wait_exponential

from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


class CacheService:
    """
    Redis-based caching service for aggressive latency optimization.

    Caches:
    - Query interpretations
    - Vector search results
    - Product metadata
    - Inventory status
    """

    # Cache key prefixes
    PREFIX_QUERY = "query:"
    PREFIX_INTENT = "intent:"
    PREFIX_PRODUCT = "product:"
    PREFIX_INVENTORY = "inventory:"
    PREFIX_SEARCH = "search:"

    def __init__(self) -> None:
        """Initialize the cache service."""
        self.settings = get_settings()
        self._client: redis.Redis | None = None
        self._connected = False
        self._use_mock = not self.settings.cache_enabled

        if self._use_mock:
            self._mock_cache: dict[str, Any] = {}
            logger.info("Cache service initialized in mock mode")
        else:
            logger.info(
                "Cache service initialized",
                url=self.settings.redis_url.split("@")[-1],  # Hide password
            )

    async def _get_client(self) -> redis.Redis | None:
        """Get or create Redis client."""
        if self._use_mock:
            return None

        if self._client is None:
            try:
                import time
                start = time.time()
                logger.info(f"Connecting to Redis: {self.settings.redis_url.split('@')[-1]}")
                self._client = redis.from_url(
                    self.settings.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_timeout=2.0, # OPTIMIZATION: Fail fast
                    socket_connect_timeout=2.0
                )
                await self._client.ping()
                self._connected = True
                logger.info(f"Redis connection established in {(time.time() - start)*1000:.2f}ms")
            except Exception as e:
                logger.warning(
                    "Redis connection failed, using mock cache",
                    error=str(e),
                )
                self._use_mock = True
                self._mock_cache = {}
                return None

        return self._client

    def _generate_key(self, prefix: str, *args: Any) -> str:
        """Generate a cache key from prefix and arguments."""
        key_data = ":".join(str(arg) for arg in args)
        # Use hash for long keys
        if len(key_data) > 100:
            key_hash = hashlib.sha256(key_data.encode()).hexdigest()[:16]
            return f"{prefix}{key_hash}"
        return f"{prefix}{key_data}"

    async def get(self, key: str) -> Any | None:
        """
        Get a value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        import time
        start = time.time()
        
        if self._use_mock:
            value = self._mock_cache.get(key)
            if value:
                logger.debug("Mock cache hit", key=key)
            return value

        client = await self._get_client()
        if not client:
            return self._mock_cache.get(key)

        try:
            value = await client.get(key)
            elapsed = (time.time() - start) * 1000
            if value:
                logger.info(f"Cache HIT for {key} in {elapsed:.2f}ms")
                return json.loads(value)
            logger.info(f"Cache MISS for {key} in {elapsed:.2f}ms")
            return None
        except Exception as e:
            logger.warning("Cache get failed", key=key, error=str(e))
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> bool:
        """
        Set a value in cache.

        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl_seconds: Optional TTL, defaults to settings.cache_ttl_seconds

        Returns:
            True if successful
        """
        ttl = ttl_seconds or self.settings.cache_ttl_seconds

        if self._use_mock:
            self._mock_cache[key] = value
            logger.debug("Mock cache set", key=key)
            return True

        client = await self._get_client()
        if not client:
            self._mock_cache[key] = value
            return True

        try:
            # Convert datetime objects to strings for JSON serialization
            serialized = json.dumps(value, default=self._json_serializer)
            await client.setex(key, ttl, serialized)
            logger.debug("Cache set", key=key, ttl=ttl)
            return True
        except Exception as e:
            logger.warning("Cache set failed", key=key, error=str(e))
            return False
    
    def _json_serializer(self, obj):
        """JSON serializer for objects not serializable by default json code"""
        from datetime import datetime, date
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        raise TypeError(f"Type {type(obj)} not serializable")

    async def delete(self, key: str) -> bool:
        """Delete a key from cache."""
        if self._use_mock:
            self._mock_cache.pop(key, None)
            return True

        client = await self._get_client()
        if not client:
            self._mock_cache.pop(key, None)
            return True

        try:
            await client.delete(key)
            return True
        except Exception as e:
            logger.warning("Cache delete failed", key=key, error=str(e))
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern."""
        if self._use_mock:
            keys_to_delete = [k for k in self._mock_cache if k.startswith(pattern.rstrip("*"))]
            for key in keys_to_delete:
                del self._mock_cache[key]
            return len(keys_to_delete)

        client = await self._get_client()
        if not client:
            return 0

        try:
            count = 0
            async for key in client.scan_iter(match=pattern):
                await client.delete(key)
                count += 1
            return count
        except Exception as e:
            logger.warning("Cache delete pattern failed", pattern=pattern, error=str(e))
            return 0

    # -------------------------------------------------------------------------
    # Specialized Cache Methods
    # -------------------------------------------------------------------------

    async def cache_intent(
        self,
        query: str,
        intent_data: dict[str, Any],
    ) -> bool:
        """Cache a query intent interpretation."""
        key = self._generate_key(self.PREFIX_INTENT, query.lower().strip())
        return await self.set(key, intent_data, ttl_seconds=3600)  # 1 hour

    async def get_cached_intent(self, query: str) -> dict[str, Any] | None:
        """Get cached intent interpretation."""
        key = self._generate_key(self.PREFIX_INTENT, query.lower().strip())
        return await self.get(key)

    async def cache_search_results(
        self,
        query: str,
        filters: dict[str, Any] | None,
        results: list[dict[str, Any]],
    ) -> bool:
        """Cache search results."""
        filter_str = json.dumps(filters, sort_keys=True) if filters else ""
        key = self._generate_key(self.PREFIX_SEARCH, query.lower(), filter_str)
        return await self.set(key, results, ttl_seconds=300)  # 5 minutes

    async def get_cached_search_results(
        self,
        query: str,
        filters: dict[str, Any] | None,
    ) -> list[dict[str, Any]] | None:
        """Get cached search results."""
        filter_str = json.dumps(filters, sort_keys=True) if filters else ""
        key = self._generate_key(self.PREFIX_SEARCH, query.lower(), filter_str)
        return await self.get(key)

    async def cache_product(
        self,
        product_id: str,
        product_data: dict[str, Any],
    ) -> bool:
        """Cache product data."""
        key = self._generate_key(self.PREFIX_PRODUCT, product_id)
        return await self.set(key, product_data, ttl_seconds=1800)  # 30 minutes

    async def get_cached_product(self, product_id: str) -> dict[str, Any] | None:
        """Get cached product data."""
        key = self._generate_key(self.PREFIX_PRODUCT, product_id)
        return await self.get(key)

    async def cache_inventory(
        self,
        product_id: str,
        inventory_data: dict[str, Any],
    ) -> bool:
        """Cache inventory status."""
        key = self._generate_key(self.PREFIX_INVENTORY, product_id)
        return await self.set(key, inventory_data, ttl_seconds=60)  # 1 minute (real-time)

    async def get_cached_inventory(self, product_id: str) -> dict[str, Any] | None:
        """Get cached inventory status."""
        key = self._generate_key(self.PREFIX_INVENTORY, product_id)
        return await self.get(key)

    async def invalidate_product_cache(self, product_id: str) -> None:
        """Invalidate all caches related to a product."""
        await self.delete(self._generate_key(self.PREFIX_PRODUCT, product_id))
        await self.delete(self._generate_key(self.PREFIX_INVENTORY, product_id))

    async def invalidate_search_cache(self) -> None:
        """Invalidate all search result caches."""
        await self.delete_pattern(f"{self.PREFIX_SEARCH}*")

    # -------------------------------------------------------------------------
    # Health & Stats
    # -------------------------------------------------------------------------

    async def health_check(self) -> bool:
        """Check if cache service is operational."""
        if self._use_mock:
            return True

        client = await self._get_client()
        if not client:
            return True  # Mock is always healthy

        try:
            await client.ping()
            return True
        except Exception as e:
            logger.error("Cache health check failed", error=str(e))
            return False

    async def get_stats(self) -> dict[str, Any]:
        """Get cache statistics."""
        if self._use_mock:
            return {
                "mode": "mock",
                "keys": len(self._mock_cache),
            }

        client = await self._get_client()
        if not client:
            return {"mode": "mock", "keys": len(self._mock_cache)}

        try:
            info = await client.info("memory")
            return {
                "mode": "redis",
                "used_memory": info.get("used_memory_human", "unknown"),
                "connected_clients": info.get("connected_clients", 0),
            }
        except Exception:
            return {"mode": "redis", "status": "error"}

    async def close(self) -> None:
        """Close the Redis connection."""
        if self._client:
            await self._client.aclose()
            self._client = None


# =============================================================================
# Singleton Instance
# =============================================================================

_cache_service: CacheService | None = None


def get_cache_service() -> CacheService:
    """Get or create the cache service singleton."""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service
