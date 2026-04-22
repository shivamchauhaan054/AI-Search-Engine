"""
Application Settings Configuration.

Uses Pydantic Settings for environment-based configuration with validation.
Supports loading from .env files and environment variables.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Force-load backend/.env (absolute path) to avoid issues when the process CWD
# is not the backend directory (e.g. Uvicorn reload subprocess).
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -------------------------------------------------------------------------
    # Application Settings
    # -------------------------------------------------------------------------
    app_env: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Application environment",
    )
    app_debug: bool = Field(
        default=True,
        description="Enable debug mode",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level",
    )
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:8000,http://localhost:5173,http://localhost:5000,http://127.0.0.1:3000,http://127.0.0.1:8000,http://127.0.0.1:5173,http://127.0.0.1:5000",
        description="Comma-separated list of allowed CORS origins",
    )

    # -------------------------------------------------------------------------
    # LLM Configuration (OpenAI/ChatGPT)
    # -------------------------------------------------------------------------
    openai_api_key: str = Field(
        default="",
        description="OpenAI API key for ChatGPT",
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        description="OpenAI model to use (gpt-4o-mini, gpt-4o, gpt-3.5-turbo)",
    )
    openai_temperature: float = Field(
        default=0.7,
        description="Temperature for LLM responses",
        ge=0.0,
        le=2.0,
    )
    openai_max_tokens: int = Field(
        default=2048,
        description="Maximum tokens for LLM responses",
    )

    # -------------------------------------------------------------------------
    # Clerk Authentication
    # -------------------------------------------------------------------------
    clerk_domain: str = Field(
        default="",
        description="Clerk Domain (e.g. clean-leopard-12.clerk.accounts.dev)",
    )
    clerk_publishable_key: str = Field(
        default="",
        description="Clerk Publishable Key",
    )
    clerk_secret_key: str = Field(
        default="",
        description="Clerk Secret Key",
    )

    # -------------------------------------------------------------------------
    # Vector Database (Pinecone)
    # -------------------------------------------------------------------------
    pinecone_api_key: str = Field(
        default="",
        description="Pinecone API key",
    )
    pinecone_environment: str = Field(
        default="us-east-1",
        description="Pinecone environment/region",
    )
    pinecone_index_name: str = Field(
        default="products",
        description="Pinecone index name for product embeddings",
    )
    vector_dimension: int = Field(
        default=1536,
        description="Dimension of embedding vectors",
    )
    vector_metric: Literal["cosine", "euclidean", "dotproduct"] = Field(
        default="cosine",
        description="Distance metric for vector similarity",
    )

    # -------------------------------------------------------------------------
    # Vector Database (OpenSearch) - Alternative
    # -------------------------------------------------------------------------
    opensearch_host: str = Field(
        default="localhost",
        description="OpenSearch host",
    )
    opensearch_port: int = Field(
        default=9200,
        description="OpenSearch port",
    )
    opensearch_username: str = Field(
        default="admin",
        description="OpenSearch username",
    )
    opensearch_password: str = Field(
        default="admin",
        description="OpenSearch password",
    )
    opensearch_index_name: str = Field(
        default="products",
        description="OpenSearch index name",
    )
    use_opensearch: bool = Field(
        default=False,
        description="Use OpenSearch instead of Pinecone",
    )

    # -------------------------------------------------------------------------
    # MongoDB Configuration (Primary Product Store)
    # -------------------------------------------------------------------------
    mongodb_uri: str = Field(
        default="",
        description="MongoDB connection URI (e.g. mongodb+srv://...)",
    )
    mongodb_database: str = Field(
        default="ecommerce",
        description="MongoDB database name",
    )

    # -------------------------------------------------------------------------
    # Redis Cache
    # -------------------------------------------------------------------------
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )
    # -------------------------------------------------------------------------
    # Dataset Storage Path
    # -------------------------------------------------------------------------
    datasets_path: str = Field(
        default="datasets_uploaded",
        description="Base directory for uploaded customer datasets",
    )
    cache_ttl_seconds: int = Field(
        default=3600,
        description="Default cache TTL in seconds",
    )
    cache_enabled: bool = Field(
        default=True,
        description="Enable any form of caching",
    )
    
    # -------------------------------------------------------------------------
    # LangCache Configuration (Redis Cloud)
    # -------------------------------------------------------------------------
    langcache_enabled: bool = Field(
        default=True,
        description="Enable LangCache semantic caching",
    )
    langcache_api_key: str = Field(
        default="",
        description="LangCache API Key",
    )
    langcache_server_url: str = Field(
        default="https://aws-us-east-1.langcache.redis.io",
        description="LangCache Server URL",
    )
    langcache_cache_id: str = Field(
        default="",
        description="LangCache Cache ID",
    )

    # -------------------------------------------------------------------------
    # Shopify Configuration
    # -------------------------------------------------------------------------
    shopify_store_domain: str = Field(
        default="",
        description="Shopify store domain (e.g., your-store.myshopify.com)",
    )
    shopify_admin_api_token: str = Field(
        default="",
        description="Shopify Admin API access token",
    )
    shopify_api_version: str = Field(
        default="2024-10",
        description="Shopify API version",
    )

    # -------------------------------------------------------------------------
    # Unified Adapter (W2/Custom Platform)
    # -------------------------------------------------------------------------
    unified_api_base_url: str = Field(
        default="",
        description="Base URL for unified/custom platform API",
    )
    unified_api_key: str = Field(
        default="",
        description="API key for unified/custom platform",
    )

    # -------------------------------------------------------------------------
    # Performance Settings
    # -------------------------------------------------------------------------
    search_timeout_seconds: float = Field(
        default=10.0,
        description="Timeout for search operations",
    )
    max_concurrent_requests: int = Field(
        default=10,
        description="Maximum concurrent API requests",
    )
    retry_max_attempts: int = Field(
        default=3,
        description="Maximum retry attempts for failed operations",
    )
    target_latency_ms: int = Field(
        default=400,
        description="Target latency in milliseconds",
    )

    # -------------------------------------------------------------------------
    # Search Settings
    # -------------------------------------------------------------------------
    default_search_limit: int = Field(
        default=20,
        description="Default number of search results",
    )
    min_results_for_refinement: int = Field(
        default=3,
        description="Minimum results before triggering refinement",
    )
    similarity_threshold: float = Field(
        default=0.7,
        description="Minimum similarity score for results",
        ge=0.0,
        le=1.0,
    )

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, v: str) -> str:
        """Validate CORS origins format."""
        if not v:
            return "http://localhost:3000"
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        """Get CORS origins as a list."""
        # Support both comma and semicolon to avoid gcloud env var parsing issues
        normalized = self.cors_origins.replace(";", ",")
        return [origin.strip() for origin in normalized.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
