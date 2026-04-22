"""
FastAPI Main Application.

Production-ready FastAPI application for the AI-Driven Shopping Engine.
Includes CORS configuration, error handlers, and lifespan management.
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Force load .env file to override any stale system environment variables
# This fixes the issue where an invalid/old API key in the environment was taking precedence
# Trigger reload for env update
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger, setup_logging

logger = get_logger(__name__)


# =============================================================================
# Lifespan Management
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.

    Handles startup and shutdown events:
    - Startup: Initialize services, warm up connections
    - Shutdown: Clean up resources, close connections
    """
    # Startup
    logger.info("Application starting up...")
    setup_logging()

    settings = get_settings()
    logger.info(
        "Configuration loaded",
        environment=settings.app_env,
        debug=settings.app_debug,
    )

    # Initialize services (lazy-loaded on first use)
    # Pre-warm critical services here if needed

    # Initialize Hybrid Service (Load Models)
    # from ai_orchestrator_core.services.hybrid_recommendation_service import get_hybrid_service
    # hybrid_service = get_hybrid_service()
    
    # Initialize Database
    # from ai_orchestrator_core.services.db_service import init_db
    # await init_db()
    # from ai_orchestrator_core.services.db_service import init_db
    # await init_db()

    # Load models in background to not block startup completely
    # import asyncio
    # asyncio.create_task(hybrid_service.load_models())

    yield

    # Shutdown
    logger.info("Application shutting down...")

    # Clean up services
    from ai_orchestrator_core.services.cache_service import get_cache_service
    from ai_orchestrator_core.services.db_service import close_db

    try:
        import asyncio
        
        # Parallel cleanup with timeout
        async def cleanup():
            cache = get_cache_service()
            await cache.close()
            await close_db()

        try:
             # Shield cleanup to prevent immediate cancellation interruption
             await asyncio.wait_for(asyncio.shield(cleanup()), timeout=3.0)
        except asyncio.TimeoutError:
             logger.warning("Shutdown cleanup timed out")
        except asyncio.CancelledError:
             logger.warning("Shutdown cleanup cancelled")
        except Exception as e:
             logger.error(f"Shutdown cleanup error: {e}")
             
    except Exception as e:
        logger.error(f"General shutdown failure: {e}")

    logger.info("Shutdown complete")


# =============================================================================
# Application Factory
# =============================================================================


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    settings = get_settings()

    app = FastAPI(
        title="AI-Driven Shopping Engine",
        description="Multi-agent e-commerce search system powered by LangGraph and Gemini",
        version="1.0.0",
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        openapi_url="/openapi.json" if settings.is_development else None,
        lifespan=lifespan,
    )

    # Configure CORS
    allow_origins = settings.cors_origins_list

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers
    register_exception_handlers(app)

    # Include routers
    from ai_orchestrator_core.api.routes import products, health, analytics, auth, widget, search, cart, wishlist, orders, customers

    app.include_router(health.router, prefix="/health", tags=["Health"])
    app.include_router(products.router, prefix="/products", tags=["Products"])
    app.include_router(analytics.router, prefix="/metrics", tags=["Analytics"])
    app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
    app.include_router(widget.router, prefix="/widget", tags=["Widget"])
    app.include_router(search.router, prefix="/ai", tags=["AI Search"])
    app.include_router(cart.router, prefix="/cart", tags=["Cart"])
    app.include_router(wishlist.router, prefix="/wishlist", tags=["Wishlist"])
    app.include_router(orders.router, prefix="/orders", tags=["Orders"])
    app.include_router(customers.router, prefix="/customers", tags=["Customers"])

    logger.info("FastAPI application created", routes=len(app.routes))

    return app


# =============================================================================
# Exception Handlers
# =============================================================================


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers."""

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        logger.warning("Value error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=400,
            content={
                "error": "Bad Request",
                "message": str(exc),
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.error(
            "Unhandled exception",
            error=str(exc),
            path=request.url.path,
            exc_info=exc,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": "An unexpected error occurred",
            },
        )


# =============================================================================
# Application Instance
# =============================================================================

app = create_app()


# =============================================================================
# Root Endpoint
# =============================================================================


@app.get("/")
async def root() -> dict[str, Any]:
    """Root endpoint with API info."""
    return {
        "name": "AI-Driven Shopping Engine",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/docs",
    }
