from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, HttpUrl
from typing import Optional
from sqlalchemy import select
from ai_orchestrator_core.models.sql_models import WidgetConfigModel, MerchantModel
from ai_orchestrator_core.services.db_service import AsyncSessionLocal
from ai_orchestrator_core.utils.logger import get_logger
import uuid

router = APIRouter()
logger = get_logger(__name__)

# Models
class WidgetConfigValues(BaseModel):
    primary_color: str = "#000000"
    font_family: str = "Inter"
    persona: str = "friendly"
    welcome_message: Optional[str] = None

# Endpoints
@router.post("/config")
async def save_widget_config(
    config: WidgetConfigValues,
    x_merchant_id: str | None = Header(None, alias="X-Merchant-ID")
):
    """
    Save or update widget configuration.
    """
    if not x_merchant_id:
        raise HTTPException(status_code=400, detail="X-Merchant-ID required")
        
    async with AsyncSessionLocal() as session:
        # Check existing
        result = await session.execute(select(WidgetConfigModel).where(WidgetConfigModel.merchant_id == x_merchant_id))
        existing = result.scalar_one_or_none()
        
        if existing:
            existing.primary_color = config.primary_color
            existing.font_family = config.font_family
            existing.persona = config.persona
            existing.welcome_message = config.welcome_message
        else:
            new_config = WidgetConfigModel(
                id=str(uuid.uuid4()),
                merchant_id=x_merchant_id,
                primary_color=config.primary_color,
                font_family=config.font_family,
                persona=config.persona,
                welcome_message=config.welcome_message
            )
            session.add(new_config)
        
        await session.commit()
    
    return {"success": True, "message": "Widget configuration saved"}

@router.get("/config")
async def get_widget_config(shop_id: str):
    """
    Get widget configuration by shop ID (Public endpoint for widget).
    """
    async with AsyncSessionLocal() as session:
        # Try fetch config directly
        result = await session.execute(select(WidgetConfigModel).where(WidgetConfigModel.merchant_id == shop_id))
        config = result.scalar_one_or_none()
        
        if config:
            return {
                "primary_color": config.primary_color,
                "font_family": config.font_family,
                "persona": config.persona,
                "welcome_message": config.welcome_message
            }
        
        return {
            "primary_color": "#000000",
            "font_family": "Inter",
            "persona": "friendly",
            "welcome_message": None
        }

@router.get("/snippet")
async def get_widget_snippet(shop_id: str):
    """
    Generate the HTML snippet for the widget.
    """
    # In production, this would point to the real CDN URL
    script_url = "https://cdn.ai-search.com/widget.js" 
    
    snippet = f"""<script src="{script_url}" data-shop="{shop_id}" defer></script>"""
    
    return {
        "shop_id": shop_id,
        "script_url": script_url,
        "snippet": snippet
    }
