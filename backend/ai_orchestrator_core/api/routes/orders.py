from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from ai_orchestrator_core.auth.deps import get_current_user
from ai_orchestrator_core.models.user_model import User
from ai_orchestrator_core.models.cart_model import CartItem
from ai_orchestrator_core.config.settings import get_settings

router = APIRouter()
settings = get_settings()

class Order(BaseModel):
    id: str  # Generated ID
    user_id: str
    items: List[CartItem]
    total_amount: float
    status: str = "pending"
    created_at: datetime
    shipping_address: Optional[dict] = None

async def get_db():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    return client[settings.mongodb_database]

@router.get("/", response_model=List[Order])
async def get_orders(current_user: User = Depends(get_current_user)):
    db = await get_db()
    cursor = db.orders.find({"user_id": current_user.email}).sort("created_at", -1)
    orders = await cursor.to_list(length=50)
    
    # Map _id to id
    for order in orders:
        order["id"] = str(order["_id"])
        
    return orders

@router.post("/create")
async def create_order(order_data: dict, current_user: User = Depends(get_current_user)):
    db = await get_db()
    
    # In a real app, verify cart total, process payment, etc.
    # For MVP consolidation:
    
    new_order = {
        "user_id": current_user.email,
        "items": order_data.get("items", []),
        "total_amount": order_data.get("total_amount", 0.0),
        "status": "processing",
        "created_at": datetime.utcnow(),
        "shipping_address": order_data.get("shipping_address")
    }
    
    result = await db.orders.insert_one(new_order)
    
    # Clear cart
    await db.carts.delete_one({"_id": current_user.email})
    
    return {"message": "Order placed successfully", "order_id": str(result.inserted_id)}
