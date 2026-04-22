from datetime import datetime
from typing import List, Optional, Any
from sqlalchemy import String, Float, Integer, Boolean, JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, relationship

class Base(DeclarativeBase):
    pass

class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True) # UUID
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    phone: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Relationships
    merchants: Mapped[List["MerchantModel"]] = relationship(back_populates="user")

class MerchantModel(Base):
    __tablename__ = "merchants"

    id: Mapped[str] = mapped_column(String, primary_key=True) # UUID
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    store_name: Mapped[str] = mapped_column(String)
    store_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    user: Mapped["UserModel"] = relationship(back_populates="merchants")
    products: Mapped[List["ProductModel"]] = relationship(back_populates="merchant")
    integrations: Mapped[List["IntegrationModel"]] = relationship(back_populates="merchant")
    search_logs: Mapped[List["SearchLogModel"]] = relationship(back_populates="merchant")
    data_mappings: Mapped[List["DataMappingModel"]] = relationship(back_populates="merchant")
    widget_config: Mapped[Optional["WidgetConfigModel"]] = relationship(back_populates="merchant", uselist=False)

class ProductModel(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    merchant_id: Mapped[Optional[str]] = mapped_column(ForeignKey("merchants.id"), nullable=True) # For now optional to support legacy
    
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String, default="USD")
    category: Mapped[str] = mapped_column(String, nullable=False)
    
    # Store lists as JSON
    tags: Mapped[List[str]] = mapped_column(JSON, default=list)
    semantic_tags: Mapped[List[str]] = mapped_column(JSON, default=list)
    images: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    image_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    vendor: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    # Inventory
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    in_stock: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    merchant: Mapped[Optional["MerchantModel"]] = relationship(back_populates="products")

    def to_dict(self):
        return {
            "id": self.id,
            "merchant_id": self.merchant_id,
            "title": self.title,
            "description": self.description,
            "price": self.price,
            "currency": self.currency,
            "category": self.category,
            "tags": self.tags,
            "semantic_tags": self.semantic_tags,
            "image_url": self.image_url,
            "images": self.images,
            "vendor": self.vendor,
            "quantity": self.quantity,
            "in_stock": self.in_stock,
        }

class IntegrationModel(Base):
    __tablename__ = "integrations"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    merchant_id: Mapped[str] = mapped_column(ForeignKey("merchants.id"))
    platform: Mapped[str] = mapped_column(String) # shopify, manual, etc
    access_token: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    last_sync: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    merchant: Mapped["MerchantModel"] = relationship(back_populates="integrations")

class SearchLogModel(Base):
    __tablename__ = "search_logs"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    merchant_id: Mapped[str] = mapped_column(ForeignKey("merchants.id"))
    query: Mapped[str] = mapped_column(String)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    results_count: Mapped[int] = mapped_column(Integer)
    
    merchant: Mapped["MerchantModel"] = relationship(back_populates="search_logs")

class WidgetConfigModel(Base):
    __tablename__ = "widget_configs"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    merchant_id: Mapped[str] = mapped_column(ForeignKey("merchants.id"), unique=True)
    
    primary_color: Mapped[str] = mapped_column(String, default="#000000")
    font_family: Mapped[str] = mapped_column(String, default="Inter")
    persona: Mapped[str] = mapped_column(String, default="friendly")
    welcome_message: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    merchant: Mapped["MerchantModel"] = relationship(back_populates="widget_config")

class DataMappingModel(Base):
    __tablename__ = "data_mappings"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    merchant_id: Mapped[str] = mapped_column(ForeignKey("merchants.id"))
    name: Mapped[str] = mapped_column(String) # e.g. "default", "shopify_import"
    mapping_config: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    merchant: Mapped["MerchantModel"] = relationship(back_populates="data_mappings")

# Update MerchantModel to include relationship
# I need to do this in a separate chunk or just rely on back_populates if I can't edit MerchantModel easily here.
# I can use MultiReplace to do both.
