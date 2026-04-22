from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class CartItem(BaseModel):
    product_id: str
    quantity: int = 1
    price: float
    title: str
    image_url: Optional[str] = None
    selected_options: dict = {}

class Cart(BaseModel):
    user_id: str = Field(..., alias="_id") # Use email or user ID as key
    items: List[CartItem] = []
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    total_price: float = 0.0
