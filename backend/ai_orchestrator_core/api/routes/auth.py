from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from pydantic import BaseModel
from typing import Optional

from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.auth.deps import get_current_user

router = APIRouter()
logger = get_logger(__name__)
settings = get_settings()

# DB Helper
async def get_db():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.mongodb_database]
    return db

class SyncUserRequest(BaseModel):
    clerkId: str
    email: str = ""
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    imageUrl: Optional[str] = None

@router.post("/sync-user", dependencies=[Depends(get_current_user)])
async def sync_user(user_data: SyncUserRequest):
    """
    Sync Clerk user data to MongoDB.
    This ensures we have a local record of the user for analytics and potential role management.
    """
    try:
        db = await get_db()
        users_collection = db.users
        
        update_data = {
            "clerkId": user_data.clerkId,
            "email": user_data.email,
            "name": f"{user_data.firstName or ''} {user_data.lastName or ''}".strip(),
            "firstName": user_data.firstName,
            "lastName": user_data.lastName,
            "imageUrl": user_data.imageUrl,
            "last_synced_at": datetime.utcnow(),
        }

        # ---------------------------------------------------------------------
        # Identity Stability Logic (Fix for changing Clerk IDs)
        # ---------------------------------------------------------------------
        # Check if user exists by EMAIL first (Stable Identifier)
        if user_data.email:
             existing_user = await users_collection.find_one({"email": user_data.email})
             
             if existing_user:
                 old_clerk_id = existing_user.get("clerkId")
                 # If we found the user by email, but the Clerk ID is different, it means
                 # their ID changed (re-login/reset). We must MIGRATE their data.
                 if old_clerk_id and old_clerk_id != user_data.clerkId:
                     logger.info(f"Identity Change Detected for {user_data.email}: Migrating data from {old_clerk_id} to {user_data.clerkId}")
                     
                     # 1. Migrate MongoDB Products
                     migration_result = await db.products.update_many(
                         {"merchant_id": old_clerk_id},
                         {"$set": {"merchant_id": user_data.clerkId}}
                     )
                     logger.info(f"Migrated {migration_result.modified_count} products to new Clerk ID.")
                     
                     # 2. Note: Vector DB Migration isn't needed seamlessly here because
                     # we are switching to Email-based namespaces in deps.py.

        # Upsert user based on clerkId (Standard Sync)
        result = await users_collection.update_one(
            {"clerkId": user_data.clerkId},
            {"$set": update_data, "$setOnInsert": {"created_at": datetime.utcnow(), "role": "user"}},
            upsert=True
        )
        
        logger.info(f"Synced user {user_data.clerkId}: matched={result.matched_count}, modified={result.modified_count}, upserted={result.upserted_id}")
        return {"status": "success", "message": "User synced"}
        
    except Exception as e:
        logger.error(f"Failed to sync user: {e}")
        raise HTTPException(status_code=500, detail=str(e))
