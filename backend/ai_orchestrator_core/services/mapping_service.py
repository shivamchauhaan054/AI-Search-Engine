import json
import uuid
from typing import Dict, List, Any, Optional
from sqlalchemy import select
from ai_orchestrator_core.models.sql_models import DataMappingModel, MerchantModel
from ai_orchestrator_core.services.db_service import AsyncSessionLocal
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

class MappingService:
    
    async def get_mapping(self, merchant_id: str, name: str = "default") -> Optional[Dict[str, str]]:
        """Retrieve a saved mapping template."""
        async with AsyncSessionLocal() as session:
            stmt = select(DataMappingModel).where(
                DataMappingModel.merchant_id == merchant_id,
                DataMappingModel.name == name
            )
            result = await session.execute(stmt)
            mapping_model = result.scalar_one_or_none()
            if mapping_model:
                return mapping_model.mapping_config
            return None

    async def save_mapping(self, merchant_id: str, mapping: Dict[str, str], name: str = "default"):
        """Save a mapping template."""
        async with AsyncSessionLocal() as session:
            # Check if exists
            stmt = select(DataMappingModel).where(
                DataMappingModel.merchant_id == merchant_id,
                DataMappingModel.name == name
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.mapping_config = mapping
            else:
                new_mapping = DataMappingModel(
                    id=str(uuid.uuid4()),
                    merchant_id=merchant_id,
                    name=name,
                    mapping_config=mapping
                )
                session.add(new_mapping)
            
            await session.commit()

    def apply_mapping(self, row: Dict[str, Any], mapping: Dict[str, str]) -> Dict[str, Any]:
        """
        Apply mapping to a single row.
        mapping format: { "target_field": "source_column" }
        """
        mapped_row = {}
        for target_field, source_col in mapping.items():
            if source_col in row:
                mapped_row[target_field] = row[source_col]
        
        # Keep unmapped fields if they match target schema? 
        # Or strict? Let's be flexible: if target field is in row, keep it.
        # But priority is mapping.
        
        return mapped_row

    def guess_mapping(self, columns: List[str]) -> Dict[str, str]:
        """
        Guess mapping based on common column names.
        """
        msg = {}
        # Simple heuristics
        common_maps = {
            "title": ["title", "name", "product_name", "item_name"],
            "description": ["description", "desc", "details", "body"],
            "price": ["price", "cost", "amount", "msrp"],
            "category": ["category", "type", "kind", "collection"],
            "sku": ["sku", "id", "product_id", "code"],
            "quantity": ["quantity", "qty", "stock", "inventory"],
            "image_url": ["image", "image_url", "photo", "img"],
            "vendor": ["vendor", "brand", "manufacturer"]
        }
        
        cols_lower = {c.lower(): c for c in columns}
        
        for target, variations in common_maps.items():
            for v in variations:
                if v in cols_lower:
                    msg[target] = cols_lower[v]
                    break
        
        return msg

_mapping_service = MappingService()

def get_mapping_service():
    return _mapping_service
