from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from core.database import get_db_session
from schemas.product import ProductOut, ProductCreate, ProductUpdate, ProductSearchRequest, ProductSearchResponse
from schemas.common import BaseResponse
from crud.product_repo import (
    get_product_by_name, 
    get_all_products, 
    create_product, 
    update_product, 
    delete_product,
    search_products
)


logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check() -> BaseResponse:
    """Health check endpoint for products service."""
    return BaseResponse(
        success=True,
        message="Products service is healthy",
        data={"service": "products", "status": "ok"}
    )


@router.get("/{name}", response_model=ProductOut)
async def get_product(
    name: str, 
    db: Session = Depends(get_db_session)
) -> ProductOut:
    """
    Get a specific product by name.
    
    Args:
        name: Product name
        db: Database session
        
    Returns:
        Product details
        
    Raises:
        HTTPException: If product not found
    """
    try:
        logger.info(f"Getting product: {name}")
        prod = get_product_by_name(db, name)
        
        if not prod:
            logger.warning(f"Product not found: {name}")
            raise HTTPException(status_code=404, detail="Product not found")
            
        return prod
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting product {name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve product")


@router.get("/", response_model=List[ProductOut])
async def list_products(
    skip: int = Query(0, ge=0, description="Number of products to skip"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of products to return"),
    db: Session = Depends(get_db_session)
) -> List[ProductOut]:
    """
    List all products with pagination.
    
    Args:
        skip: Number of products to skip
        limit: Maximum number of products to return
        db: Database session
        
    Returns:
        List of products
    """
    try:
        logger.info(f"Listing products: skip={skip}, limit={limit}")
        products = get_all_products(db, skip=skip, limit=limit)
        return products
        
    except Exception as e:
        logger.error(f"Error listing products: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve products")


@router.post("/", response_model=ProductOut)
async def create_new_product(
    product: ProductCreate,
    db: Session = Depends(get_db_session)
) -> ProductOut:
    """
    Create a new product.
    
    Args:
        product: Product creation data
        db: Database session
        
    Returns:
        Created product
        
    Raises:
        HTTPException: If creation fails or product already exists
    """
    try:
        logger.info(f"Creating product: {product.name}")
        
        # Check if product already exists
        existing = get_product_by_name(db, product.name)
        if existing:
            raise HTTPException(status_code=400, detail="Product already exists")
            
        created_product = create_product(db, product)
        logger.info(f"Product created successfully: {created_product.name}")
        return created_product
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        raise HTTPException(status_code=500, detail="Failed to create product")


@router.put("/{name}", response_model=ProductOut)
async def update_existing_product(
    name: str,
    product: ProductUpdate,
    db: Session = Depends(get_db_session)
) -> ProductOut:
    """
    Update an existing product.
    
    Args:
        name: Product name to update
        product: Product update data
        db: Database session
        
    Returns:
        Updated product
        
    Raises:
        HTTPException: If product not found or update fails
    """
    try:
        logger.info(f"Updating product: {name}")
        
        existing = get_product_by_name(db, name)
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")
            
        updated_product = update_product(db, existing, product)
        logger.info(f"Product updated successfully: {updated_product.name}")
        return updated_product
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product {name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update product")


@router.delete("/{name}")
async def delete_existing_product(
    name: str,
    db: Session = Depends(get_db_session)
) -> BaseResponse:
    """
    Delete a product.
    
    Args:
        name: Product name to delete
        db: Database session
        
    Returns:
        Deletion confirmation
        
    Raises:
        HTTPException: If product not found or deletion fails
    """
    try:
        logger.info(f"Deleting product: {name}")
        
        existing = get_product_by_name(db, name)
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")
            
        delete_product(db, existing)
        logger.info(f"Product deleted successfully: {name}")
        
        return BaseResponse(
            success=True,
            message=f"Product '{name}' deleted successfully",
            data={"deleted_product": name}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting product {name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete product")


@router.post("/search", response_model=ProductSearchResponse)
async def search_products_endpoint(
    request: ProductSearchRequest,
    db: Session = Depends(get_db_session)
) -> ProductSearchResponse:
    """
    Search products with various filters.
    
    Args:
        request: Search request with query and filters
        db: Database session
        
    Returns:
        Search results with matching products
    """
    try:
        logger.info(f"Searching products: {request.query}")
        
        results = search_products(
            db=db,
            query=request.query,
            category=request.category,
            min_price=request.min_price,
            max_price=request.max_price,
            skip=request.skip,
            limit=request.limit
        )
        
        return ProductSearchResponse(
            success=True,
            message=f"Found {len(results)} products",
            data={"products": results, "total": len(results)}
        )
        
    except Exception as e:
        logger.error(f"Error searching products: {e}")
        raise HTTPException(status_code=500, detail="Failed to search products")
