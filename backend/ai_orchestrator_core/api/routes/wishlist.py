from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List
from motor.motor_asyncio import AsyncIOMotorClient
from ai_orchestrator_core.auth.deps import get_current_user
from ai_orchestrator_core.models.user_model import User
from ai_orchestrator_core.config.settings import get_settings

router = APIRouter()
settings = get_settings()

class WishlistItem(BaseModel):
    product_id: str
    title: str

class Wishlist(BaseModel):
    user_id: str
    items: List[WishlistItem]

async def get_db():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    return client[settings.mongodb_database]

@router.get("/", response_model=Wishlist)
async def get_wishlist(current_user: User = Depends(get_current_user)):
    db = await get_db()
    wishlist = await db.wishlists.find_one({"_id": current_user.email})
    
    if not wishlist:
        return Wishlist(user_id=current_user.email, items=[])
    
    return Wishlist(user_id=current_user.email, items=wishlist.get("items", []))

@router.post("/toggle/{product_id}")
async def toggle_wishlist(product_id: str, item: WishlistItem, current_user: User = Depends(get_current_user)):
    db = await get_db()
    
    wishlist = await db.wishlists.find_one({"_id": current_user.email})
    if not wishlist:
        wishlist = {"_id": current_user.email, "items": []}
    
    items = wishlist.get("items", [])
    exists = any(i["product_id"] == product_id for i in items)
    
    if exists:
        await db.wishlists.update_one(
            {"_id": current_user.email},
            {"$pull": {"items": {"product_id": product_id}}}
        )
        return {"message": "Removed from wishlist", "added": False}
    else:
        await db.wishlists.update_one(
            {"_id": current_user.email},
            {"$push": {"items": item.dict()}},
            upsert=True
        )
        return {"message": "Added to wishlist", "added": True}
