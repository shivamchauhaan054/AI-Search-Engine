"""
Analytics Service

Stores and aggregates analytics events in MongoDB.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from ai_orchestrator_core.services.mongo_service import get_mongo_db

EventType = Literal["search", "click", "add_to_cart", "purchase"]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def record_event(
    *,
    user_id: str,
    event_type: EventType,
    query: str | None = None,
    product_id: str | None = None,
    results_count: int | None = None,
    latency_ms: float | None = None,
    cache_hit: bool | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    db = get_mongo_db()
    doc: dict[str, Any] = {
        "user_id": user_id,
        "event_type": event_type,
        "created_at": _utcnow(),
    }
    if query is not None:
        doc["query"] = query
    if product_id is not None:
        doc["product_id"] = product_id
    if results_count is not None:
        doc["results_count"] = int(results_count)
        doc["has_results"] = int(results_count) > 0
    if latency_ms is not None:
        doc["latency_ms"] = float(latency_ms)
    if cache_hit is not None:
        doc["cache_hit"] = bool(cache_hit)
    if metadata:
        doc["metadata"] = metadata

    await db.analytics_events.insert_one(doc)


