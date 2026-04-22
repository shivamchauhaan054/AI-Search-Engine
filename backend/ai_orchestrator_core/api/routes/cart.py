from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from ai_orchestrator_core.auth.deps import get_current_user
from ai_orchestrator_core.models.user_model import User
from ai_orchestrator_core.models.cart_model import Cart, CartItem
from ai_orchestrator_core.config.settings import get_settings
from datetime import datetime

router = APIRouter()
settings = get_settings()

async def get_db():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    return client[settings.mongodb_database]

@router.get("/", response_model=Cart)
async def get_cart(current_user: User = Depends(get_current_user)):
    db = await get_db()
    cart = await db.carts.find_one({"_id": current_user.email}) # Using email as ID for simplicity in migration
    
    if not cart:
        # Return empty cart structure
        return Cart(_id=current_user.email, items=[])
    
    return cart

@router.post("/add")
async def add_to_cart(item: CartItem, current_user: User = Depends(get_current_user)):
    db = await get_db()
    
    # Check if cart exists
    cart = await db.carts.find_one({"_id": current_user.email})
    
    if not cart:
        cart = {
            "_id": current_user.email,
            "items": [],
            "updated_at": datetime.utcnow()
        }
    
    # Logic to update item if exists, else add
    items = cart.get("items", [])
    existing_item = next((i for i in items if i["product_id"] == item.product_id), None)
    
    if existing_item:
        existing_item["quantity"] += item.quantity
    else:
        items.append(item.dict())
        
    # Recalculate total (optional, usually done on frontend but good for validation)
    
    await db.carts.update_one(
        {"_id": current_user.email},
        {"$set": {"items": items, "updated_at": datetime.utcnow()}},
        upsert=True
    )
    
    return {"message": "Item added to cart", "cart_size": len(items)}

@router.delete("/remove/{product_id}")
async def remove_from_cart(product_id: str, current_user: User = Depends(get_current_user)):
    db = await get_db()
    
    await db.carts.update_one(
        {"_id": current_user.email},
        {"$pull": {"items": {"product_id": product_id}}}
    )
    
    return {"message": "Item removed from cart"}
