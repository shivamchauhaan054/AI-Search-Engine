"""
Products Routes.

Provides endpoints for product management:
- POST /products/tag - Tag products with AI
- GET /products/{id} - Get product details
- POST /products/sync - Sync with platform
"""

from typing import Any

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query, UploadFile, File, Form, Header, Depends
import pandas as pd
import io
import shutil
import json
from pathlib import Path
from pydantic import BaseModel, Field

from ai_orchestrator_core.adapters.base_adapter import get_adapter
from ai_orchestrator_core.schemas.state_schema import Product, ProductCategory
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.services.mapping_service import get_mapping_service
from ai_orchestrator_core.workflows.tagging_graph import run_batch_tagging
from ai_orchestrator_core.services.llm_service import get_llm_service

from ai_orchestrator_core.workflows.tagging_graph import run_batch_tagging
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.auth.deps import get_current_active_user, get_current_user_optional
from ai_orchestrator_core.models.user_model import User

logger = get_logger(__name__)

DATASETS_DIR = Path("datasets_uploaded")
DATASETS_DIR.mkdir(exist_ok=True)


router = APIRouter()


# =============================================================================
# Request/Response Models
# =============================================================================


class ProductResponse(BaseModel):
    """Response model for product details."""

    id: str
    title: str
    description: str
    price: float
    currency: str
    category: str
    tags: list[str]
    semantic_tags: list[str]
    image_url: str | None
    images: list[str]
    vendor: str | None
    in_stock: bool | None = None
    quantity: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TagProductRequest(BaseModel):
    """Request model for tagging a single product."""

    product_id: str = Field(..., description="Product ID to tag")


class BatchTagRequest(BaseModel):
    """Request model for batch tagging."""

    batch_size: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Number of products to tag",
    )


class TagResponse(BaseModel):
    """Response model for tagging operations."""

    product_id: str
    tags: list[str]
    success: bool
    message: str | None = None


class BatchTagResponse(BaseModel):
    """Response model for batch tagging."""

    total_products: int
    products_tagged: int
    products_failed: int
    elapsed_ms: float
    status: str


class SyncRequest(BaseModel):
    """Request model for platform sync."""

    force: bool = Field(
        default=False,
        description="Force full sync even if cached",
    )


class ViewRequest(BaseModel):
    """Request model for tracking product views."""
    
    product_id: str
    user_id: str | None = None
    timestamp: float | None = None
    context: str | None = None # e.g., "search: red shoes"


# =============================================================================
# Endpoints
# =============================================================================





@router.post("/tag", response_model=TagResponse)
async def tag_product(
    request: TagProductRequest,
    current_user: User = Depends(get_current_active_user)
) -> TagResponse:
    """
    Generate AI semantic tags for a single product.

    Uses Gemini to analyze the product and generate
    semantic tags for improved search relevance.
    """
    logger.info("Tag product request", product_id=request.product_id, user=current_user.email)

    adapter = get_adapter()
    llm_service = get_llm_service()

    try:
        # Fetch product
        product = await adapter.get_product_by_id(request.product_id, merchant_id=current_user.id)

        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"Product not found: {request.product_id}",
            )

        # Generate tags
        tags = await llm_service.generate_semantic_tags(
            title=product.title,
            description=product.description,
            category=product.category.value,
            price=product.price,
        )

        # Update product on platform
        success = await adapter.update_product_tags(request.product_id, tags, merchant_id=current_user.id)

        return TagResponse(
            product_id=request.product_id,
            tags=tags,
            success=success,
            message="Tags generated and updated" if success else "Tags generated but update failed",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Tag product failed", product_id=request.product_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to tag product: {str(e)}",
        )


@router.post("/tag/batch", response_model=BatchTagResponse)
async def batch_tag_products(
    request: BatchTagRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user)
) -> BatchTagResponse:
    """
    Run batch AI tagging on multiple products.

    Processes products that need semantic tags and updates
    both the e-commerce platform and vector database.
    """
    logger.info("Batch tag request", batch_size=request.batch_size, user=current_user.email)

    try:
        # Run the tagging workflow
        # Note: run_batch_tagging likely needs to be updated to support merchant_id/namespace context
        # For this MVP step, we will assume it handles internal logic or we update it later.
        # But wait, run_batch_tagging is in workflows... filtering by user requires passing user_id context.
        # Let's start passing user_id context.
        
        # TODO: Update run_batch_tagging to accept merchant_id filter
        result = await run_batch_tagging(batch_size=request.batch_size, merchant_id=current_user.id)

        return BatchTagResponse(
            total_products=result.total_products,
            products_tagged=result.products_tagged,
            products_failed=result.products_failed,
            elapsed_ms=result.elapsed_ms,
            status=result.status,
        )

    except Exception as e:
        logger.error("Batch tagging failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Batch tagging failed: {str(e)}",
        )


async def _run_sync_process(force: bool = False, merchant_id: str = None):
    """Background task to sync all products for a specific user."""
    logger.info("Starting background sync process", force=force, merchant_id=merchant_id)
    if not merchant_id:
        logger.warning("Sync process started without merchant_id - aborting safety check")
        return

    # Set status to indexing
    try:
        session_store.set_sync_status(merchant_id, "indexing", 0)
    except:
        pass # Handle if session_store doesn't support this yet (we will add it)

    adapter = get_adapter()
    
    # Import services here to avoid potential circular imports if any
    from ai_orchestrator_core.services.vector_db import get_vector_db_service
    vector_db = get_vector_db_service()
    llm_service = get_llm_service()

    page = 1
    limit = 10  # Reduced batch size for stability
    total_synced = 0
    total_fetched = 0

    while True:
        try:
            logger.info(f"Syncing batch {page}", limit=limit)
            # Pass merchant_id filter to adapter
            products = await adapter.get_products(limit=limit, page=page, merchant_id=merchant_id)
            
            if not products:
                logger.info("No more products to sync", page=page)
                break
                
            total_fetched += len(products)
            
            # Prepare texts for batch embedding
            texts_to_embed = []
            valid_products_batch = []
            
            for product in products:
                 # Check for essential fields to avoid errors
                 if not product.title:
                     continue
                     
                 embed_text = f"{product.title} {product.description or ''} {product.category.value if hasattr(product.category, 'value') else product.category}"
                 texts_to_embed.append(embed_text)
                 valid_products_batch.append(product)
            
            if texts_to_embed:
                try:
                    embeddings = await llm_service.generate_embeddings_batch(texts_to_embed)
                    
                    # Upsert to vector DB with Namespace = merchant_id
                    if embeddings:
                        await vector_db.upsert_products(valid_products_batch, embeddings, namespace=merchant_id)
                        total_synced += len(embeddings)
                        logger.info(f"Synced batch {page} successfully", count=len(embeddings))
                        
                except Exception as e:
                    logger.error(f"Failed to process batch {page}", error=str(e))


            
            page += 1
            
        except Exception as e:
            logger.error(f"Sync process failed at page {page}", error=str(e))
            break

    logger.info("Sync process completed", total_fetched=total_fetched, total_synced=total_synced)
    try:
        session_store.set_sync_status(merchant_id, "completed", 100)
    except:
        pass


@router.post("/sync")
async def sync_products(
    request: SyncRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user)
) -> dict[str, Any]:
    """
    Trigger background sync of products from platform to vector database.
    """
    logger.info("Sync products request received", force=request.force, user=current_user.email)

    background_tasks.add_task(_run_sync_process, request.force, merchant_id=current_user.id)

    return {
        "status": "accepted",
        "message": "Product synchronization started in background",
    }


@router.post("/{product_id}/sync")
async def sync_product(
    product_id: str, 
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user)
) -> dict[str, bool]:
    """
    Sync a single product to the vector database.
    """
    logger.info("Sync product request", product_id=product_id, user=current_user.email)
    
    async def _sync_single_product(pid: str, uid: str):
        try:
            adapter = get_adapter()
            from ai_orchestrator_core.services.vector_db import get_vector_db_service
            vector_db = get_vector_db_service()
            llm_service = get_llm_service()
            
            product = await adapter.get_product_by_id(pid, merchant_id=uid)
            if not product:
                logger.error(f"Product {pid} not found for sync")
                return

            embed_text = f"{product.title} {product.description} {product.category.value if hasattr(product.category, 'value') else product.category}"
            embedding = await llm_service.generate_embedding(embed_text)
            
            await vector_db.upsert_products([product], [embedding], namespace=uid)
            logger.info(f"Successfully synced product {pid} for user {uid}")
            
        except Exception as e:
            logger.error(f"Failed to sync product {pid}", error=str(e))

    background_tasks.add_task(_sync_single_product, product_id, current_user.id)
    return {"success": True}


from ai_orchestrator_core.services.session_store import get_session_store

# In-memory session store (Simulating Redis/Flink)
session_store = get_session_store()


@router.get("/sync/status")
async def get_sync_status(
    current_user: User = Depends(get_current_active_user)
) -> dict[str, Any]:
    """
    Get the status of the background sync/indexing process.
    """
    try:
        status = session_store.get_sync_status(current_user.id)
        return status
    except AttributeError:
        # Fallback if session store mock doesn't have the method yet
        return {"status": "completed", "progress": 100} 



@router.post("/{product_id}/view")
async def track_view(
    product_id: str, 
    request: ViewRequest,
    current_user: User = Depends(get_current_active_user)
) -> dict[str, bool]:
    """
    Track a product view event for session modeling.
    """
    try:
        # User ID from token is authoritative
        user_id = current_user.id
        
        # Verify ownership or access? 
        # For now, we mainly track that THIS user viewed THIS product.
        
        session_store.add_view(user_id, product_id, request.timestamp or 0)

        return {"success": True}
    except Exception as e:
        logger.error(f"Failed to track view: {e}")
        return {"success": False}


@router.get("/recommendations")
async def get_recommendations(
    limit: int = 10,
    current_user: User = Depends(get_current_active_user)
) -> dict[str, Any]:
    """
    Get personalized recommendations based on session history.
    """
    user_id = current_user.id
    
    # Use VectorDBService for multi-tenant isolation
    from ai_orchestrator_core.services.vector_db import get_vector_db_service
    vector_db = get_vector_db_service()
    
    logger.info(f"Rec Request: Fetching for user_id={user_id}")
    
    # Get last interaction (View or Search)
    last_interaction = session_store.get_last_interaction(user_id)
    
    logger.info(f"Rec Request: Last interaction for {user_id}: {last_interaction}")
    
    try:
        recommendations = []
        
        # 1. Content-Based / Session-Based
        if last_interaction:
            logger.info(f"Rec Request: Using session context ({last_interaction['type']})")



            
            # Context vector to search with
            query_vector = None
            
            if last_interaction["type"] == "view":
                product_id = last_interaction["data"]["productId"]
                adapter = get_adapter()
                product = await adapter.get_product_by_id(product_id, merchant_id=user_id)
                if product:
                    # Generate embedding for the viewed product to find similar ones
                    # Ideally we have this cached or stored, but for now re-generate or fetch
                    # Optimization: In real app, fetch embedding from Pinecone by ID if supported (fetch)
                    # Pinecone fetch:
                    # fetch_response = await vector_db.fetch([product_id], namespace=user_id)
                    # if fetch_response and fetch_response.get('vectors'): ...
                    
                    # For MVP, let's just generate embedding from text again to be safe/simple
                    from ai_orchestrator_core.services.llm_service import get_llm_service
                    llm_service = get_llm_service()
                    embed_text = f"{product.title} {product.description} {product.category.value if hasattr(product.category, 'value') else product.category}"
                    query_vector = await llm_service.generate_embedding(embed_text)

            elif last_interaction["type"] == "search":
                query = last_interaction["data"]["query"]
                from ai_orchestrator_core.services.llm_service import get_llm_service
                llm_service = get_llm_service()
                query_vector = await llm_service.generate_embedding(query)
            
            if query_vector:
                # Search Pinecone with Namespace
                raw_recs = await vector_db.search(
                    query_embedding=query_vector,
                    top_k=limit,
                    namespace=user_id
                )
                
                # Format results
                for r in raw_recs:
                    meta = r.get("metadata", {})
                    recommendations.append({
                        "id": r["id"],
                        "title": meta.get("title", "Unknown"),
                        "description": meta.get("description", ""),
                        "price": float(meta.get("price", 0.0)),
                        "category": meta.get("category", "Other"),
                        "image_url": meta.get("image_url"),
                        "rating": float(meta.get("rating", 4.5)), 
                        "score": r["score"]
                    })

        # 2. Fallback to Default Products (Trending/Newest)
        if not recommendations:
            logger.info(f"Rec Request: No interaction or context for {user_id}. Falling back to default products.")
            adapter = get_adapter()
            products = await adapter.get_products(limit=limit, merchant_id=user_id)
            
            recommendations = [
                {
                    "id": p.id,
                    "title": p.title,
                    "description": p.description,
                    "price": p.price,
                    "category": p.category.value if hasattr(p.category, "value") else p.category,
                    "image_url": p.image_url,
                    "rating": 4.5, 
                }
                for p in products
            ]

        return {
            "user_id": user_id,
            "count": len(recommendations),
            "recommendations": recommendations 
        }
    except Exception as e:
        logger.error(f"Recommendation failed: {e}")
        return {"recommendations": []}



@router.delete("/reset")
async def reset_user_data(
    current_user: User = Depends(get_current_active_user)
) -> dict[str, Any]:
    """
    Reset (Delete) all product data for the current user.
    Clears MongoDB products and Pinecone vectors.
    """
    merchant_id = current_user.id
    logger.warning(f"Resetting all data for merchant {merchant_id}")
    
    deleted_mongo = 0
    deleted_vectors = False
    
    try:
        # 1. Delete from MongoDB
        adapter = get_adapter()
        if hasattr(adapter, 'delete_all_products'):
             deleted_mongo = await adapter.delete_all_products(merchant_id)
        
        # 2. Delete from Pinecone
        from ai_orchestrator_core.services.vector_db import get_vector_db_service
        vector_db = get_vector_db_service()
        deleted_vectors = await vector_db.delete_all(namespace=merchant_id)
        
        # 3. Clear session store status
        try:
             session_store.set_sync_status(merchant_id, "idle", 0)
        except:
             pass

        message = f"Reset complete. Deleted {deleted_mongo} products from DB and cleaned vector store."
        if deleted_mongo == 0:
            message = "Database is already clean. No products found to delete."

        return {
            "success": True,
            "message": message,
            "deleted_count": deleted_mongo
        }
    except Exception as e:
        logger.error(f"Reset failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class MappingRequest(BaseModel):
    mapping: dict[str, str]
    name: str = "default"

@router.post("/mapping")
async def save_mapping_config(
    request: MappingRequest,
    current_user: User = Depends(get_current_active_user)
):
    """
    Save a column mapping configuration for a merchant.
    """
    service = get_mapping_service()
    await service.save_mapping(current_user.id, request.mapping, request.name)
    return {"success": True, "message": "Mapping saved"}

@router.post("/upload")
async def upload_products(
    file: UploadFile = File(...),
    mapping_config: str | None = Form(None), # JSON string
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user: User = Depends(get_current_active_user)
):
    """
    Upload a CSV or Excel file of products.
    Supports column mapping, multi-tenancy via Merchant ID, and dynamic metadata.
    """
    # Use User ID as Merchant ID
    # Use User ID as Merchant ID
    x_merchant_id = current_user.id
    logger.info(f"Received file upload from User: {current_user.email} (ID: {x_merchant_id})")
    logger.info(f"File: {file.filename}")
    
    valid_extensions = ['.csv', '.xlsx', '.xls']
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in valid_extensions:
        raise HTTPException(status_code=400, detail="Only CSV and Excel files are allowed")

    try:
        contents = await file.read()
        file_buffer = io.BytesIO(contents)
        
        if file_ext == '.csv':
            df = pd.read_csv(file_buffer)
        else:
            df = pd.read_excel(file_buffer)
            
        # Normalize columns (lowercase, strip)
        # We keep original columns for metadata but use normalized for mapping
        original_columns = list(df.columns)
        normalized_map = {c: str(c).lower().strip().replace(' ', '_') for c in df.columns}
        df.rename(columns=normalized_map, inplace=True)
        
        # Remove duplicate columns if any (keep first)
        df = df.loc[:, ~df.columns.duplicated()]
        
        # Determine Mapping
        mapping_service = get_mapping_service()
        active_mapping = {}
        
        if mapping_config:
            try:
                active_mapping = json.loads(mapping_config)
            except:
                pass
        
        if not active_mapping and x_merchant_id:
            # Try loading saved mapping
            saved = await mapping_service.get_mapping(x_merchant_id)
            if saved:
                active_mapping = saved
        
        if not active_mapping:
            # Fallback to guessing
            active_mapping = mapping_service.guess_mapping(df.columns.tolist())
            
        # Apply Mapping (target -> source)
        # We want to identify known fields
        # Known fields in our Product Schema
        product_fields = {
            "title", "description", "price", "currency", "category",
            "image_url", "vendor", "sku", "tags", "semantic_tags", "id", "merchant_id"
        }

        # Invert mapping to rename columns in DF to match Product Schema
        rename_map = {source: target for target, source in active_mapping.items() if source in df.columns}
        df.rename(columns=rename_map, inplace=True)
        
        # Remove duplicate columns if any (keep first) - Fix for Series Ambiguity Error
        df = df.loc[:, ~df.columns.duplicated()]
        
        # Ensure required columns
        # Allow 'product_name' as alias for title
        if 'title' not in df.columns:
             if 'product_name' in df.columns: df.rename(columns={'product_name': 'title'}, inplace=True)
             if 'title' not in df.columns:
                # Last ditch effort: look for 'name'
                if 'name' in df.columns: df.rename(columns={'name': 'title'}, inplace=True)
                else:
                    raise HTTPException(status_code=400, detail="Missing required column: title (or product_name)")

        # Generate IDs
        # Priority: ASIN > UPC > ID > UUID
        import uuid
        
        def generate_id(row):
            if 'asin' in row and pd.notna(row['asin']) and str(row['asin']).strip():
                return str(row['asin']).strip()
            if 'upc' in row and pd.notna(row['upc']) and str(row['upc']).strip():
                return str(row['upc']).strip()
            if 'id' in row and pd.notna(row['id']) and str(row['id']).strip():
                return str(row['id']).strip()
            return str(uuid.uuid4())

        df['id'] = df.apply(generate_id, axis=1)

        # Cleaning & Conversion Helpers
        def clean_float(val, default=0.0):
            if pd.isna(val) or val is None:
                return default
            try:
                return float(val)
            except (ValueError, TypeError):
                return default

        def clean_str(val, default=""):
            if pd.isna(val) or val is None:
                return default
            return str(val).strip()

        # Iterate rows
        products_to_upsert = []
        for _, row in df.iterrows():
            # Extract standard fields
            title = clean_str(row.get('title'))
            description = clean_str(row.get('description'))
            price = clean_float(row.get('price'))
            currency = clean_str(row.get('currency'), "USD")
            category_val = clean_str(row.get('category'), "other")
            
            image_url = None
            if 'image_url' in row and pd.notna(row['image_url']):
                image_url = str(row['image_url']).strip()
            # fallback to 'image' column
            elif 'image' in row and pd.notna(row['image']):
                 image_url = str(row['image']).strip()
                 
            vendor = clean_str(row.get('vendor')) or clean_str(row.get('brand')) or clean_str(row.get('manufacturer'))

            # Quantity handling
            # Default to 100 (In Stock) if not specified, to prevent AI from filtering it out
            quantity = 100 
            if 'quantity' in row and pd.notna(row['quantity']):
                try:
                    quantity = int(clean_float(row['quantity']))
                except:
                    # Handle "In Stock" text
                    if str(row['quantity']).lower() == "in stock": quantity = 100
            elif 'availability' in row:
                 # Check availability column text
                 if str(row['availability']).lower() == "in stock": quantity = 100
                 
            # -----------------------------------------------------------------
            # METADATA EXTRACTION
            # -----------------------------------------------------------------
            # Anything NOT in product_fields or standard mapped columns goes to metadata
            metadata = {}
            for col in df.columns:
                if col not in product_fields and col != 'quantity':
                    val = row[col]
                    if pd.notna(val):
                        # Convert numpy types to python types for MongoDB
                        if hasattr(val, 'item'):
                            val = val.item()
                        metadata[col] = val

            product_data = {
                "id": str(row['id']),
                "merchant_id": x_merchant_id,
                "title": title,
                "description": description,
                "price": price,
                "currency": currency,
                "category": category_val,
                "tags": [], # Could parse from 'keywords' or 'tags' column if exists
                "semantic_tags": [],
                "image_url": image_url,
                "images": [image_url] if image_url else [],
                "vendor": vendor,
                "quantity": quantity,
                "in_stock": quantity > 0,
                "metadata": metadata
            }
            products_to_upsert.append(product_data)

        # Upsert to DB
        adapter = get_adapter()
        count = await adapter.bulk_upsert_products(products_to_upsert)
        
        # Trigger background sync to generate embeddings automatically
        logger.info(f"Triggering automatic background sync/embedding generation for {len(products_to_upsert)} products")
        background_tasks.add_task(_run_sync_process, force=True, merchant_id=x_merchant_id)
        
        return {
            "message": "File processed successfully",
            "filename": file.filename,
            "records_processed": len(products_to_upsert),
            "records_saved": count,
            "used_mapping": active_mapping
        }

    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")



@router.get("/stats")
async def get_product_stats(
    current_user: User = Depends(get_current_active_user)
) -> dict[str, Any]:
    """
    Get product statistics for the current user.
    """
    logger.info("Get product stats request", user=current_user.email)
    
    adapter = get_adapter()
    
    try:
        total_products = 0
        if hasattr(adapter, 'count_products'):
             total_products = await adapter.count_products(current_user.id)
        
        last_sync = "Never"
        try:
             # Try to get meaningful last sync status
             status = session_store.get_sync_status(current_user.id)
             if status and status.get("status") == "completed":
                 # In a real app we'd store the timestamp of completion
                 # For now, if completed, we say "Recently" or just "Completed"
                 last_sync = "Recently"
             elif status and status.get("status") == "indexing":
                 last_sync = "Syncing..."
        except:
             pass

        return {
            "total_products": total_products,
            "last_sync": last_sync
        }
    except Exception as e:
        logger.error(f"Failed to get product stats: {e}")
        return {"total_products": 0, "last_sync": "Error"}


@router.get("")
async def list_products(
    category: str | None = None,
    search: str | None = None,
    sort: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    merchant_id: str | None = None,
    current_user: User | None = Depends(get_current_user_optional)
) -> dict[str, Any]:
    """
    List products with optional filtering.

    Returns products from the e-commerce platform
    with optional category and search filters.
    """
    display_email = current_user.email if current_user else "Anonymous"
    merchant_id_param = merchant_id
    logger.info("List products request", category=category, search=search, user=display_email, merchant=merchant_id_param)

    adapter = get_adapter()
    
    # -------------------------------------------------------------------------
    # Identity Stabilization Logic
    # -------------------------------------------------------------------------
    # If user is logged in, we MUST use their ID (Email) as the merchant_id.
    # We ignore the frontend's merchant_id param if it differs, because frontend
    # might be holding onto an old Clerk ID.
    resolved_merchant_id = merchant_id
    
    if current_user:
        resolved_merchant_id = current_user.id # This is the Email (from deps.py)
        logger.info(f"Enforcing stable merchant_id: {resolved_merchant_id}")
    
    if not resolved_merchant_id and merchant_id_param:
        resolved_merchant_id = merchant_id_param

    try:
        products = await adapter.get_products(
            query=search,
            category=category,
            limit=limit,
            sort=sort,
            merchant_id=resolved_merchant_id
        )

        return {
            "count": len(products),
            "products": [
                {
                    "id": p.id,
                    "title": p.title,
                    "description": p.description,
                    "price": p.price,
                    "category": p.category.value,
                    "image_url": p.image_url,
                    "rating": 4.5,
                    "reviews": 100,
                }
                for p in products
            ],
        }

    except Exception as e:
        logger.error("List products failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list products: {str(e)}",
        )


@router.get("/trending")
async def get_trending_products(
    limit: int = 8,
    merchant_id: str | None = None,
    current_user: User | None = Depends(get_current_user_optional)
) -> dict[str, Any]:
    """
    Get trending/popular products.
    
    Returns products that are currently trending or most bought.
    Used for "Most Bought This Week" section.
    """
    display_email = current_user.email if current_user else "Anonymous"
    logger.info("Trending products request", limit=limit, user=display_email)
    
    adapter = get_adapter()
    
    # -------------------------------------------------------------------------
    # Identity Stabilization Logic
    # -------------------------------------------------------------------------
    resolved_merchant_id = merchant_id
    
    if current_user:
        resolved_merchant_id = current_user.id # This is the Email (from deps.py)
        logger.info(f"Enforcing stable merchant_id for trending: {resolved_merchant_id}")
    
    if not resolved_merchant_id and merchant_id:
        resolved_merchant_id = merchant_id

    try:
        # Get products (in a real scenario, this would be sorted by sales/popularity)
        products = await adapter.get_products(limit=limit, merchant_id=resolved_merchant_id)

        return {
            "count": len(products),
            "trending": [
                {
                    "id": p.id,
                    "title": p.title,
                    "description": p.description[:100] if p.description else "",
                    "price": p.price,
                    "category": p.category.value if hasattr(p.category, 'value') else p.category,
                    "image_url": p.image_url,
                    "rating": 4.5,
                    "reviews": 150,
                    "tag": "Trending" if i < 2 else "Popular" if i < 4 else None
                }
                for i, p in enumerate(products)
            ],
        }

    except Exception as e:
        logger.error("Trending products failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get trending products: {str(e)}",
        )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    current_user: User = Depends(get_current_active_user)
) -> ProductResponse:
    """
    Get product details by ID.

    Fetches product from the configured e-commerce platform
    and includes real-time inventory status.
    """
    logger.info("Get product request", product_id=product_id, user=current_user.email)

    adapter = get_adapter()

    try:
        # Pass merchant_id (user.id) to ensure data isolation
        product = await adapter.get_product_by_id(product_id, merchant_id=current_user.id)

        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"Product not found: {product_id}",
            )

        # Get inventory status
        inventory = await adapter.get_inventory([product_id])
        inv_item = inventory.get(product_id)

        return ProductResponse(
            id=product.id,
            title=product.title,
            description=product.description,
            price=product.price,
            currency=product.currency,
            category=product.category.value,
            tags=product.tags,
            semantic_tags=product.semantic_tags,
            image_url=product.image_url,
            images=product.images,
            vendor=product.vendor,
            in_stock=inv_item.is_available if inv_item else None,
            quantity=inv_item.quantity if inv_item else None,
            metadata=product.metadata,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Get product failed", product_id=product_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get product: {str(e)}",
        )
