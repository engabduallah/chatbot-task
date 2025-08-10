from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from typing import Optional, List

from .common import BaseResponse


class ProductBase(BaseModel):
    """Base product schema"""
    name: str
    price: Decimal
    description: Optional[str] = None


class ProductCreate(ProductBase):
    """Schema for creating a product"""
    category: Optional[str] = None


class ProductUpdate(BaseModel):
    """Schema for updating a product"""
    name: Optional[str] = None
    price: Optional[Decimal] = None
    description: Optional[str] = None
    category: Optional[str] = None


class ProductRead(ProductBase):
    """Schema for reading a product"""
    id: int
    category: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductOut(ProductRead):
    """Output schema for product (alias for backward compatibility)"""
    pass


class ProductSearchRequest(BaseModel):
    """Request schema for product search"""
    query: str = Field(..., description="Search query for products")
    category: Optional[str] = Field(None, description="Filter by category")
    min_price: Optional[Decimal] = Field(None, ge=0, description="Minimum price filter")
    max_price: Optional[Decimal] = Field(None, ge=0, description="Maximum price filter")
    skip: int = Field(0, ge=0, description="Number of products to skip")
    limit: int = Field(50, ge=1, le=100, description="Maximum number of products to return")


class ProductSearchResponse(BaseResponse):
    """Response schema for product search"""
    pass


class ProductListResponse(BaseModel):
    """Response for product list with pagination"""
    products: List[ProductRead]
    total: int
    page: int
    per_page: int
