"""
State Schema Definitions for LangGraph.

Defines all Pydantic models for the graph state, including:
- GraphState: Main state object that travels between agents
- Product: Product data model
- SearchIntent: Parsed user intent with semantic expansions
- InventoryItem: Stock and price information
- SearchResult: Final search result with rankings
"""

from datetime import datetime
from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, Field


# =============================================================================
# Enums
# =============================================================================


class SearchStatus(str, Enum):
    """Status of the search workflow."""

    PENDING = "pending"
    INTERPRETING = "interpreting"
    SEARCHING = "searching"
    VALIDATING = "validating"
    REFINING = "refining"
    COMPLETED = "completed"
    FAILED = "failed"


class ProductCategory(str, Enum):
    """Product category types."""

    CLOTHING = "clothing"
    ACCESSORIES = "accessories"
    FOOTWEAR = "footwear"
    JEWELRY = "jewelry"
    HOME_DECOR = "home_decor"
    ELECTRONICS = "electronics"
    BEAUTY = "beauty"
    OTHER = "other"


class InventoryStatus(str, Enum):
    """Inventory availability status."""

    IN_STOCK = "in_stock"
    LOW_STOCK = "low_stock"
    OUT_OF_STOCK = "out_of_stock"
    PREORDER = "preorder"
    DISCONTINUED = "discontinued"


# =============================================================================
# Core Data Models
# =============================================================================


class Product(BaseModel):
    """Product data model representing an e-commerce product."""

    id: str = Field(..., description="Unique product identifier")
    merchant_id: str | None = Field(default=None, description="Merchant identifier")
    title: str = Field(..., description="Product title")
    description: str = Field(default="", description="Product description")
    price: float = Field(..., ge=0, description="Product price")
    currency: str = Field(default="USD", description="Price currency")
    category: ProductCategory = Field(
        default=ProductCategory.OTHER,
        description="Product category",
    )
    tags: list[str] = Field(default_factory=list, description="Product tags")
    semantic_tags: list[str] = Field(
        default_factory=list,
        description="AI-generated semantic tags",
    )
    image_url: str | None = Field(default=None, description="Primary image URL")
    images: list[str] = Field(default_factory=list, description="All image URLs")
    url: str | None = Field(default=None, description="Product page URL")
    vendor: str | None = Field(default=None, description="Product vendor/brand")
    sku: str | None = Field(default=None, description="Stock keeping unit")
    variants: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Product variants (size, color, etc.)",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata",
    )
    created_at: datetime | None = Field(default=None, description="Creation timestamp")
    updated_at: datetime | None = Field(default=None, description="Last update timestamp")

    class Config:
        """Pydantic configuration."""

        json_encoders = {datetime: lambda v: v.isoformat() if v else None}


class InventoryItem(BaseModel):
    """Inventory information for a product."""

    product_id: str = Field(..., description="Product identifier")
    status: InventoryStatus = Field(..., description="Stock availability status")
    quantity: int = Field(default=0, ge=0, description="Available quantity")
    reserved: int = Field(default=0, ge=0, description="Reserved quantity")
    location: str | None = Field(default=None, description="Warehouse location")
    restock_date: datetime | None = Field(
        default=None,
        description="Expected restock date",
    )
    price: float | None = Field(default=None, description="Current price (may differ from catalog)")
    sale_price: float | None = Field(default=None, description="Sale price if on discount")
    last_checked: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last inventory check timestamp",
    )

    @property
    def available_quantity(self) -> int:
        """Calculate available quantity after reservations."""
        return max(0, self.quantity - self.reserved)

    @property
    def is_available(self) -> bool:
        """Check if product is available for purchase."""
        return self.status in (InventoryStatus.IN_STOCK, InventoryStatus.LOW_STOCK)


class SearchIntent(BaseModel):
    """Parsed user search intent with semantic expansions."""

    original_query: str = Field(..., description="Original user query")
    interpreted_query: str = Field(
        default="",
        description="LLM-interpreted clean query",
    )
    semantic_terms: list[str] = Field(
        default_factory=list,
        description="Expanded semantic search terms",
    )
    mood: str | None = Field(
        default=None,
        description="Detected mood/occasion (e.g., 'elegant', 'casual', 'festive')",
    )
    budget_range: tuple[float, float] | None = Field(
        default=None,
        description="Inferred budget range (min, max)",
    )
    occasion: str | None = Field(
        default=None,
        description="Detected occasion (e.g., 'wedding', 'beach vacation')",
    )
    style_preferences: list[str] = Field(
        default_factory=list,
        description="Detected style preferences",
    )
    categories: list[ProductCategory] = Field(
        default_factory=list,
        description="Relevant product categories",
    )
    filters: dict[str, Any] = Field(
        default_factory=dict,
        description="Extracted filters (color, size, brand)",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence score of interpretation",
    )


class RefinementSuggestion(BaseModel):
    """Suggestion for refining search when results are sparse."""

    suggestion_type: str = Field(
        ...,
        description="Type of suggestion (category, term, filter)",
    )
    text: str = Field(..., description="Human-readable suggestion text")
    action: str = Field(..., description="Action to take (e.g., 'broaden_category')")
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Parameters for the action",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence in this suggestion",
    )


class SearchResult(BaseModel):
    """Individual search result with relevance scoring."""

    product: Product = Field(..., description="Product data")
    inventory: InventoryItem | None = Field(
        default=None,
        description="Real-time inventory status",
    )
    similarity_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Vector similarity score",
    )
    relevance_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Combined relevance score",
    )
    match_reasons: list[str] = Field(
        default_factory=list,
        description="Reasons why this product matched",
    )
    headline: str | None = Field(
        default=None,
        description="AI-generated product headline",
    )


# =============================================================================
# Graph State - Main State Object for LangGraph
# =============================================================================


def merge_lists(left: list, right: list) -> list:
    """Merge two lists, keeping unique items."""
    seen = set()
    result = []
    for item in left + right:
        key = str(item) if not hasattr(item, "id") else item.id
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def merge_dicts(left: dict, right: dict) -> dict:
    """Merge two dicts, with right taking precedence."""
    return {**left, **right}


class GraphState(BaseModel):
    """
    Main state object for the LangGraph search workflow.

    This state travels between all agent nodes and accumulates
    information throughout the search process.
    """

    # -------------------------------------------------------------------------
    # Request Information
    # -------------------------------------------------------------------------
    session_id: str = Field(
        default="",
        description="Unique session identifier for stateful conversations",
    )
    request_id: str = Field(
        default="",
        description="Unique request identifier for tracing",
    )
    user_query: str = Field(
        default="",
        description="Original user search query",
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Request timestamp",
    )
    user_id: str | None = Field(
        default=None,
        description="Authenticated user ID",
    )
    auth_token: str | None = Field(
        default=None,
        description="JWT token for backend API calls",
    )
    personalization_tags: list[str] = Field(
        default_factory=list,
        description="Extracted user interests (e.g. 'red', 'summer')",
    )
    user_filters: dict[str, Any] = Field(
        default_factory=dict,
        description="Explicit user-provided filters (e.g. from UI)",
    )
    language: str = Field(
        default='en',
        description="Language preference for responses (e.g., 'en', 'ja')",
    )
    limit: int = Field(
        default=30,
        description="Max number of results to return",
    )

    # -------------------------------------------------------------------------
    # Intent Interpretation
    # -------------------------------------------------------------------------
    intent: SearchIntent | None = Field(
        default=None,
        description="Parsed search intent from interpreter agent",
    )
    intent_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence in intent interpretation",
    )

    # -------------------------------------------------------------------------
    # Search Results
    # -------------------------------------------------------------------------
    candidate_product_ids: Annotated[list[str], merge_lists] = Field(
        default_factory=list,
        description="Product IDs from vector search",
    )
    products: Annotated[list[Product], merge_lists] = Field(
        default_factory=list,
        description="Retrieved product data",
    )
    inventory_status: Annotated[dict[str, InventoryItem], merge_dicts] = Field(
        default_factory=dict,
        description="Inventory status by product ID",
    )
    search_results: list[SearchResult] = Field(
        default_factory=list,
        description="Final ranked search results",
    )
    facets: dict[str, Any] = Field(
        default_factory=dict,
        description="Calculated facets (brands, sizes, etc.) from results",
    )
    featured_sections: dict[str, list[str]] = Field(
        default_factory=dict,
        description="IDs of products for featured sections (trending, bestsellers)",
    )

    # -------------------------------------------------------------------------
    # Refinement (Anti-Zero-Search)
    # -------------------------------------------------------------------------
    needs_refinement: bool = Field(
        default=False,
        description="Flag indicating sparse results need refinement",
    )
    refinement_attempts: int = Field(
        default=0,
        description="Number of refinement attempts made",
    )
    max_refinement_attempts: int = Field(
        default=2,
        description="Maximum allowed refinement attempts",
    )
    refinement_suggestions: list[RefinementSuggestion] = Field(
        default_factory=list,
        description="Suggestions for refining search",
    )

    # -------------------------------------------------------------------------
    # Streaming & UX
    # -------------------------------------------------------------------------
    streaming_headline: str = Field(
        default="",
        description="Token-by-token streaming headline",
    )
    progress_message: str = Field(
        default="",
        description="Current progress message for UI",
    )
    personalized_message: str | None = Field(
        default=None,
        description="AI-generated personalized message for the user",
    )

    # -------------------------------------------------------------------------
    # Workflow Status
    # -------------------------------------------------------------------------
    status: SearchStatus = Field(
        default=SearchStatus.PENDING,
        description="Current workflow status",
    )
    current_node: str = Field(
        default="",
        description="Current executing node name",
    )
    visited_nodes: list[str] = Field(
        default_factory=list,
        description="List of visited node names",
    )

    # -------------------------------------------------------------------------
    # Error Handling
    # -------------------------------------------------------------------------
    errors: list[str] = Field(
        default_factory=list,
        description="List of error messages",
    )
    has_error: bool = Field(
        default=False,
        description="Flag indicating an error occurred",
    )
    error_node: str | None = Field(
        default=None,
        description="Node where error occurred",
    )

    # -------------------------------------------------------------------------
    # Performance Metrics
    # -------------------------------------------------------------------------
    latency_ms: float = Field(
        default=0.0,
        description="Total latency in milliseconds",
    )
    node_timings: dict[str, float] = Field(
        default_factory=dict,
        description="Timing per node in milliseconds",
    )
    cache_hits: int = Field(
        default=0,
        description="Number of cache hits",
    )
    cache_misses: int = Field(
        default=0,
        description="Number of cache misses",
    )

    # -------------------------------------------------------------------------
    # Metadata
    # -------------------------------------------------------------------------
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata for extensibility",
    )

    class Config:
        """Pydantic configuration."""

        arbitrary_types_allowed = True
        json_encoders = {datetime: lambda v: v.isoformat() if v else None}

    def add_error(self, error: str, node: str | None = None) -> "GraphState":
        """Add an error to the state."""
        self.errors.append(error)
        self.has_error = True
        if node:
            self.error_node = node
        return self

    def mark_node_visited(self, node_name: str) -> "GraphState":
        """Mark a node as visited."""
        if node_name not in self.visited_nodes:
            self.visited_nodes.append(node_name)
        self.current_node = node_name
        return self

    def record_node_timing(self, node_name: str, timing_ms: float) -> "GraphState":
        """Record timing for a node."""
        self.node_timings[node_name] = timing_ms
        return self

    @property
    def result_count(self) -> int:
        """Get the number of search results."""
        return len(self.search_results)

    @property
    def available_products_count(self) -> int:
        """Get count of products that are in stock."""
        return sum(
            1
            for result in self.search_results
            if result.inventory and result.inventory.is_available
        )
