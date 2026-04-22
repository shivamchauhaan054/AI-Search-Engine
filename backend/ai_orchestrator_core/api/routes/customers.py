from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, File, UploadFile
import uuid
from ai_orchestrator_core.auth.deps import get_current_user
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.config.settings import get_settings
from motor.motor_asyncio import AsyncIOMotorClient
import os
import csv

router = APIRouter()
logger = get_logger(__name__)
settings = get_settings()

# DB helper
async def get_db():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.mongodb_database]
    return db

@router.post("", response_model=dict)
async def create_customer(current_user = Depends(get_current_user)):
    """Create a tenant (merchant) for the authenticated user and return its ID."""
    merchant_id = str(uuid.uuid4())
    db = await get_db()
    merchants = db.merchants
    await merchants.insert_one({
        "_id": merchant_id,
        "user_id": current_user.id,
        "store_name": f"{current_user.email}'s Store",
        "created_at": "2024-01-01T00:00:00Z"
    })
    logger.info(f"Created merchant {merchant_id} for user {current_user.id}")
    return {"merchant_id": merchant_id}

@router.post("/{merchant_id}/datasets")
async def upload_dataset(
    merchant_id: str,
    background_tasks: BackgroundTasks = None,
    file: UploadFile = File(...),
    current_user = Depends(get_current_user)
):
    """Upload CSV dataset for a specific merchant. Stores file and triggers async import."""
    # Verify ownership
    db = await get_db()
    merchant = await db.merchants.find_one({"_id": merchant_id, "user_id": current_user.id})
    if background_tasks is None:
        background_tasks = BackgroundTasks()
    if not merchant:
        raise HTTPException(status_code=404, detail="Merchant not found or unauthorized")
    # Save file
    upload_dir = os.path.join(settings.datasets_path, merchant_id)
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, "dataset.csv")
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    # Schedule background import
    background_tasks.add_task(import_csv_to_mongo, merchant_id, file_path)
    return {"status": "queued"}

async def import_csv_to_mongo(merchant_id: str, file_path: str):
    """Read CSV and insert rows into tenant‑specific product collection."""
    db = await get_db()
    collection_name = f"products_{merchant_id}"
    collection = db[collection_name]
    with open(file_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        docs = []
        for row in reader:
            doc = {
                "title": row.get("title") or row.get("name"),
                "description": row.get("description", ""),
                "price": float(row.get("price", 0)),
                "category": row.get("category", "General"),
                "image_url": row.get("image_url"),
                "rating": float(row.get("rating", 4.5)),
                "reviews_count": int(row.get("reviews_count", 0)),
            }
            docs.append(doc)
        if docs:
            await collection.insert_many(docs)
    logger.info(f"Imported {len(docs)} products into {collection_name}")
