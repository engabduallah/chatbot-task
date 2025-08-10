from __future__ import annotations
from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_
from typing import List, Optional
from decimal import Decimal

from models.product import Product
from schemas.product import ProductCreate, ProductUpdate


def get_product_by_name(db: Session, name: str) -> Product | None:
    """Get product by exact or partial name match."""
    pattern = f"%{name}%"
    stmt = select(Product).where(Product.name.ilike(pattern)).limit(1)
    return db.scalar(stmt)


def get_product_by_id(db: Session, product_id: int) -> Product | None:
    """Get product by ID."""
    return db.get(Product, product_id)


def get_all_products(db: Session, skip: int = 0, limit: int = 50) -> List[Product]:
    """Get all products with pagination."""
    stmt = select(Product).offset(skip).limit(limit).order_by(Product.created_at.desc())
    return list(db.scalars(stmt))


def create_product(db: Session, product: ProductCreate) -> Product:
    """Create a new product."""
    # Check if product with same name already exists (exact match, case-insensitive)
    existing_product = db.scalar(
        select(Product).where(func.lower(Product.name) == func.lower(product.name))
    )
    
    if existing_product:
        raise ValueError(f"Product with name '{product.name}' already exists")
    
    db_product = Product(
        name=product.name,
        price=product.price,
        description=product.description,
        category=getattr(product, 'category', None)
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


def update_product(db: Session, db_product: Product, product: ProductUpdate) -> Product:
    """Update an existing product."""
    update_data = product.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        if hasattr(db_product, field):
            setattr(db_product, field, value)
    
    db.commit()
    db.refresh(db_product)
    return db_product


def delete_product(db: Session, db_product: Product) -> None:
    """Delete a product."""
    db.delete(db_product)
    db.commit()


def search_products(
    db: Session,
    query: str,
    category: Optional[str] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    skip: int = 0,
    limit: int = 50
) -> List[Product]:
    """Search products with various filters."""
    stmt = select(Product)
    
    # Text search across name and description
    if query:
        search_pattern = f"%{query}%"
        stmt = stmt.where(
            or_(
                Product.name.ilike(search_pattern),
                Product.description.ilike(search_pattern)
            )
        )
    
    # Category filter
    if category:
        stmt = stmt.where(Product.category.ilike(f"%{category}%"))
    
    # Price range filters
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    
    # Pagination and ordering
    stmt = stmt.offset(skip).limit(limit).order_by(Product.created_at.desc())
    
    return list(db.scalars(stmt))


def count_products(db: Session) -> int:
    """Get total count of products."""
    return db.scalar(select(func.count(Product.id)))


def get_products_by_category(db: Session, category: str, skip: int = 0, limit: int = 50) -> List[Product]:
    """Get products by category."""
    stmt = select(Product).where(
        Product.category.ilike(f"%{category}%")
    ).offset(skip).limit(limit).order_by(Product.created_at.desc())
    
    return list(db.scalars(stmt))
