from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ai_orchestrator_core.auth.deps import get_current_user
from ai_orchestrator_core.models.user_model import User
from ai_orchestrator_core.services.analytics_service import record_event
from ai_orchestrator_core.services.mongo_service import get_mongo_db
from ai_orchestrator_core.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

# =============================================================================
# Models
# =============================================================================

class StatItem(BaseModel):
    label: str
    value: str
    change: str
    color: str

class TrendItem(BaseModel):
    name: str # e.g. "Mon"
    volume: int

class FunnelItem(BaseModel):
    label: str
    value: int
    percent: int
    color: str

class QueryItem(BaseModel):
    query: str
    count: int
    ctr: int

class DashboardData(BaseModel):
    stats: List[StatItem]
    trendData: List[TrendItem]
    funnelData: List[FunnelItem]
    topQueries: List[QueryItem]
    failedSearches: List[Dict[str, Any]]

# Track events from the frontend (for CTR/funnel/conversion)
class TrackEventRequest(BaseModel):
    event_type: Literal["click", "add_to_cart", "purchase"]
    query: str | None = None
    product_id: str | None = None


# Pydantic v2 + FastAPI can require explicit rebuild for locally-defined models.
# This prevents "class-not-fully-defined" errors at response serialization time.
StatItem.model_rebuild()
TrendItem.model_rebuild()
FunnelItem.model_rebuild()
QueryItem.model_rebuild()
DashboardData.model_rebuild()
TrackEventRequest.model_rebuild()


# =============================================================================
# Endpoints
# =============================================================================

@router.get("/overview", response_model=DashboardData)
async def get_dashboard_data(
    time_range: str = "7 Days",
    current_user: User = Depends(get_current_user),
):
    """
    Get all analytics data for the dashboard.
    Real-time aggregated from MongoDB `analytics_events`.
    """
    user_id = current_user.id
    logger.info("Fetching dashboard analytics", user_id=user_id, time_range=time_range)

    def _parse_range(r: str) -> tuple[datetime, datetime]:
        now = datetime.now(timezone.utc)
        rr = (r or "7 Days").strip().lower()
        if "30" in rr:
            return now - timedelta(days=30), now
        if "90" in rr:
            return now - timedelta(days=90), now
        if "year" in rr:
            start = datetime(now.year, 1, 1, tzinfo=timezone.utc)
            return start, now
        # default 7 days
        return now - timedelta(days=7), now

    start, end = _parse_range(time_range)
    duration = end - start
    prev_start, prev_end = start - duration, start

    db = get_mongo_db()
    base_match = {"user_id": user_id, "created_at": {"$gte": start, "$lt": end}}
    prev_match = {"user_id": user_id, "created_at": {"$gte": prev_start, "$lt": prev_end}}

    async def _count(event_type: str, match: dict[str, Any]) -> int:
        m = dict(match)
        m["event_type"] = event_type
        return int(await db.analytics_events.count_documents(m))

    async def _avg_latency(match: dict[str, Any]) -> float:
        pipeline = [
            {"$match": {**match, "event_type": "search", "latency_ms": {"$exists": True}}},
            {"$group": {"_id": None, "avg": {"$avg": "$latency_ms"}}},
        ]
        rows = await db.analytics_events.aggregate(pipeline).to_list(length=1)
        if not rows:
            return 0.0
        return float(rows[0].get("avg") or 0.0)

    searches = await _count("search", base_match)
    searches_prev = await _count("search", prev_match)

    clicks = await _count("click", base_match)
    clicks_prev = await _count("click", prev_match)

    add_to_cart = await _count("add_to_cart", base_match)
    purchases = await _count("purchase", base_match)

    avg_latency_ms = await _avg_latency(base_match)
    avg_latency_ms_prev = await _avg_latency(prev_match)

    # Searches with results vs failed
    results_shown = int(
        await db.analytics_events.count_documents(
            {**base_match, "event_type": "search", "has_results": True}
        )
    )

    def _pct_change(curr: float, prev: float) -> str:
        if prev <= 0:
            return "+0%"
        return f"{((curr - prev) / prev * 100):+.1f}%"

    def _pct(curr: float, denom: float) -> float:
        if denom <= 0:
            return 0.0
        return (curr / denom) * 100.0

    click_rate = _pct(clicks, searches)
    click_rate_prev = _pct(clicks_prev, searches_prev)

    # For this dashboard, treat "Conversion Rate" as "Searches that returned results"
    # i.e. Results Shown / Searches, so it increases as successful searches increase.
    conversion_rate = _pct(results_shown, searches)
    conversion_rate_prev = _pct(
        int(
            await db.analytics_events.count_documents(
                {**prev_match, "event_type": "search", "has_results": True}
            )
        ),
        searches_prev,
    )

    stats: list[dict[str, Any]] = [
        {
            "label": "Total Searches",
            "value": f"{searches:,}",
            "change": _pct_change(searches, searches_prev),
            "color": "text-blue-600 bg-blue-50",
        },
        {
            "label": "Click Rate",
            "value": f"{click_rate:.1f}%",
            "change": _pct_change(click_rate, click_rate_prev),
            "color": "text-green-600 bg-green-50",
        },
        {
            "label": "Avg Response Time",
            "value": f"{(avg_latency_ms / 1000):.1f}s",
            "change": _pct_change(avg_latency_ms_prev / 1000, avg_latency_ms / 1000),
            "color": "text-orange-600 bg-orange-50",
        },
        {
            "label": "Conversion Rate",
            "value": f"{conversion_rate:.1f}%",
            "change": _pct_change(conversion_rate, conversion_rate_prev),
            "color": "text-purple-600 bg-purple-50",
        },
    ]

    # Trend: bucket by day (7/30/90) or month (year)
    is_year = "year" in (time_range or "").lower()
    if is_year:
        date_format = "%b"  # Jan, Feb...
        group_id = {"y": {"$year": "$created_at"}, "m": {"$month": "$created_at"}}
        sort = {"_id.y": 1, "_id.m": 1}
        label_from = lambda y, m: datetime(y, m, 1, tzinfo=timezone.utc).strftime(date_format)
    else:
        group_id = {
            "y": {"$year": "$created_at"},
            "m": {"$month": "$created_at"},
            "d": {"$dayOfMonth": "$created_at"},
        }
        sort = {"_id.y": 1, "_id.m": 1, "_id.d": 1}
        label_from = lambda y, m, d: datetime(y, m, d, tzinfo=timezone.utc).strftime("%a")

    trend_pipeline = [
        {"$match": {**base_match, "event_type": "search"}},
        {"$group": {"_id": group_id, "volume": {"$sum": 1}}},
        {"$sort": sort},
    ]
    trend_rows = await db.analytics_events.aggregate(trend_pipeline).to_list(length=400)
    trend_data: list[dict[str, Any]] = []
    for r in trend_rows:
        _id = r["_id"]
        if is_year:
            name = label_from(int(_id["y"]), int(_id["m"]))
        else:
            name = label_from(int(_id["y"]), int(_id["m"]), int(_id["d"]))
        trend_data.append({"name": name, "volume": int(r["volume"])})

    # Top queries + CTR (clicks per query / searches per query)
    top_queries_pipeline = [
        {"$match": {**base_match, "event_type": "search", "query": {"$exists": True}}},
        {"$group": {"_id": "$query", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10},
    ]
    top_rows = await db.analytics_events.aggregate(top_queries_pipeline).to_list(length=10)
    top_queries: list[dict[str, Any]] = []
    for row in top_rows:
        q = row["_id"]
        q_count = int(row["count"])
        q_clicks = int(
            await db.analytics_events.count_documents(
                {**base_match, "event_type": "click", "query": q}
            )
        )
        ctr = int(round(_pct(q_clicks, q_count)))
        top_queries.append({"query": q, "count": q_count, "ctr": ctr})

    failed_pipeline = [
        {
            "$match": {
                **base_match,
                "event_type": "search",
                "has_results": False,
                "query": {"$exists": True},
            }
        },
        {"$group": {"_id": "$query", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 6},
    ]
    failed_rows = await db.analytics_events.aggregate(failed_pipeline).to_list(length=6)
    failed_searches = [{"query": r["_id"], "count": int(r["count"])} for r in failed_rows]

    # Funnel (best-effort; some stages may be 0 until frontend sends events)
    def _funnel_item(label: str, value: int, color: str) -> dict[str, Any]:
        # Percent is relative to Searches; it may exceed 100 when users click/add-to-cart
        # multiple times per search. The frontend caps the bar at 100% and shows an icon.
        pct = int(round(_pct(value, searches)))
        return {
            "label": label,
            "value": value,
            "percent": pct,
            "color": color,
        }

    funnel_data = [
        _funnel_item("Searches", searches, "bg-blue-600"),
        _funnel_item("Results Shown", results_shown, "bg-indigo-500"),
        _funnel_item("Clicks", clicks, "bg-purple-500"),
        _funnel_item("Add to Cart", add_to_cart, "bg-violet-500"),
        _funnel_item("Purchases", purchases, "bg-fuchsia-500"),
    ]

    return {
        "stats": stats,
        "trendData": trend_data,
        "funnelData": funnel_data,
        "topQueries": top_queries,
        "failedSearches": failed_searches,
    }


@router.post("/event")
async def track_event(
    payload: TrackEventRequest,
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """
    Track a user interaction event for analytics (CTR/funnel/conversion).
    """
    await record_event(
        user_id=current_user.id,
        event_type=payload.event_type,
        query=payload.query,
        product_id=payload.product_id,
    )
    return {"status": "ok"}
