"""
Product Service Module

Handles product search, creation, and management operations.
Provides natural language processing for product queries and creation.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Dict, Any, List, Tuple, Optional

from sqlalchemy.orm import Session

from crud.product_repo import (
    get_product_by_name, 
    create_product, 
    search_products,
    get_products_by_category
)
from schemas.product import ProductCreate


# Constants
PRODUCT_CATEGORIES = ['electronics', 'health', 'home', 'books', 'sports', 'other']


def describe_product(db: Session, name: str) -> Tuple[str, Optional[Dict[str, Any]]]:
    """
    Enhanced product search that handles various search patterns.
    
    Args:
        db: Database session
        name: Product name or search query
        
    Returns:
        Tuple of (response_message, metadata_dict)
    """
    # Clean the search query
    search_query = clean_product_query(name)
    
    # Check if this is a category search
    if search_query.lower() in PRODUCT_CATEGORIES:
        products = get_products_by_category(db, search_query, limit=10)
        
        if not products:
            return (f"No products found in the '{search_query}' category.", None)
        
        meta = {
            "search_query": search_query,
            "search_type": "category",
            "total_found": len(products),
            "products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "price": float(p.price),
                    "description": p.description,
                    "category": p.category
                }
                for p in products
            ]
        }
        
        reply = f"Found {len(products)} products in '{search_query}' category:\n\n"
        for i, prod in enumerate(products[:8], 1):  # Show top 8 for categories
            reply += f"{i}. {prod.name} - ${float(prod.price):.2f}\n"
            if prod.description:
                reply += f"   {prod.description[:60]}{'...' if len(prod.description) > 60 else ''}\n"
            reply += "\n"
        
        if len(products) > 8:
            reply += f"... and {len(products) - 8} more products in this category."
        
        return reply, meta
    
    # First try exact/partial match
    prod = get_product_by_name(db, search_query)
    if prod:
        meta = {"id": prod.id, "name": prod.name, "price": float(prod.price), "description": prod.description}
        reply = f"Product {prod.name}: ${float(prod.price):.2f}. {prod.description or ''}"
        return reply, meta
    
    # If no exact match, try comprehensive search
    products = search_products(db, search_query, limit=10)
    
    if not products:
        return (f"No products found matching '{search_query}'. Try a different search term or browse all products.", None)
    
    if len(products) == 1:
        # Single result
        prod = products[0]
        meta = {"id": prod.id, "name": prod.name, "price": float(prod.price), "description": prod.description}
        reply = f"Found: {prod.name} - ${float(prod.price):.2f}. {prod.description or ''}"
        return reply, meta
    
    # Multiple results
    meta = {
        "search_query": search_query,
        "total_found": len(products),
        "products": [
            {
                "id": p.id,
                "name": p.name,
                "price": float(p.price),
                "description": p.description,
                "category": p.category
            }
            for p in products
        ]
    }
    
    reply = f"Found {len(products)} products matching '{search_query}':\n\n"
    for i, prod in enumerate(products[:5], 1):  # Show top 5
        reply += f"{i}. {prod.name} - ${float(prod.price):.2f} ({prod.category})\n"
        if prod.description:
            reply += f"   {prod.description[:80]}{'...' if len(prod.description) > 80 else ''}\n"
        reply += "\n"
    
    if len(products) > 5:
        reply += f"... and {len(products) - 5} more products. Use more specific search terms to narrow results."
    
    return reply, meta


def clean_product_query(query: str) -> str:
    """
    Clean and normalize product search query.
    
    Args:
        query: Raw search query string
        
    Returns:
        Cleaned query string or "all" for show-all patterns
    """
    # Check for "show all" or "all products" patterns first
    if re.search(r'\b(show\s+all|all\s+products?|everything|browse\s+all)\b', query, re.I):
        return "all"
    
    # Define stop words to remove
    stop_words = {
        'find', 'show', 'search', 'get', 'looking', 'want', 'need',
        'products', 'product', 'items', 'item', 'for', 'me',
        'please', 'can', 'you'
    }
    
    # Convert to lowercase and split
    words = query.lower().split()
    
    # Remove stop words but keep important ones
    filtered_words = []
    for word in words:
        # Remove punctuation
        clean_word = re.sub(r'[^\w\s]', '', word)
        if clean_word and clean_word not in stop_words:
            filtered_words.append(clean_word)
    
    # Special handling for "all" keyword
    if 'all' in words and len(filtered_words) <= 1:
        return "all"
    
    # If nothing left after filtering, use original query
    if not filtered_words:
        return query.strip()
    
    return ' '.join(filtered_words)


def extract_product_info(text: str) -> Dict[str, Any]:
    """Extract product information from text using patterns"""
    
    # Try to extract structured information
    info = {}
    
    # Look for name patterns - more comprehensive
    name_patterns = [
        r"name[:\s]*([^,\n\$]+)",
        r"called[:\s]*([^,\n\$]+)", 
        r"product[:\s]+([^,\n\$]+?)(?:\s*\$|\s*price|\s*for|\s*category|$)",
        r"item[:\s]*([^,\n\$]+)",
        r"add\s+product\s+([^,\n\$]+?)(?:\s*\$|\s*price|\s*for|\s*category|$)"
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            candidate_name = match.group(1).strip()
            # Clean up the name
            candidate_name = re.sub(r'\s+', ' ', candidate_name)  # normalize spaces
            if candidate_name and len(candidate_name) > 1:
                info['name'] = candidate_name
                break
    
    # Look for price patterns  
    price_patterns = [
        r"price[:\s]*\$?(\d+\.?\d*)",
        r"\$(\d+\.?\d*)",
        r"costs?[:\s]*\$?(\d+\.?\d*)",
        r"(\d+\.?\d*)\s*dollars?"
    ]
    
    for pattern in price_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                info['price'] = float(match.group(1))
                break
            except ValueError:
                continue
    
    # Look for category patterns
    category_patterns = [
        r"category[:\s]*([^,\n]+)",
        r"type[:\s]*([^,\n]+)",
        r"section[:\s]*([^,\n]+)"
    ]
    
    for pattern in category_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            info['category'] = match.group(1).strip()
            break
    
    # Look for description patterns
    desc_patterns = [
        r"description[:\s]*([^,\n]+)",
        r"about[:\s]*([^,\n]+)",
        r"details[:\s]*([^,\n]+)"
    ]
    
    for pattern in desc_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            info['description'] = match.group(1).strip()
            break
    
    # If no structured info found, try to guess from free text
    if not info.get('name'):
        # Enhanced heuristic for extracting name and price
        # Remove "add product" prefix if present
        clean_text = re.sub(r'^(add\s+product\s+)', '', text, flags=re.IGNORECASE).strip()
        
        # Try to find price in the text
        price_match = re.search(r'\$?(\d+\.?\d*)', clean_text)
        if price_match:
            if not info.get('price'):
                info['price'] = float(price_match.group(1))
            
            # Use words before price as name (be more greedy)
            price_pos = clean_text.find(price_match.group(0))
            before_price = clean_text[:price_pos].strip()
            if before_price and len(before_price) > 1:
                # Clean up the name but keep more words
                before_price = re.sub(r'\s+', ' ', before_price)
                # Don't truncate too aggressively - keep the full name
                info['name'] = before_price
            
            # Use words after price as description if no description yet
            if not info.get('description'):
                after_price = clean_text[price_pos + len(price_match.group(0)):].strip()
                if after_price and len(after_price) > 3:
                    info['description'] = after_price
        else:
            # No price found, use first few words as name, rest as description
            words = clean_text.split()
            if len(words) >= 1:
                # Take first 2-3 words as name
                name_words = words[:min(3, len(words))]
                info['name'] = ' '.join(name_words)
                
                if len(words) > 3:
                    info['description'] = ' '.join(words[3:])
    
    return info


def create_product_from_text(db: Session, text: str) -> Tuple[str, Optional[Dict[str, Any]]]:
    """
    Create a product from natural language text.
    
    Args:
        db: Database session
        text: Natural language text describing the product
        
    Returns:
        Tuple of (response_message, metadata_dict)
    """
    
    try:
        # Extract product information
        info = extract_product_info(text)
        
        # Validate required fields
        if not info.get('name'):
            return ("I need at least a product name to create a product. Please provide more details like 'Add product iPhone for $999'", None)
        
        # Set defaults for missing fields
        if not info.get('price'):
            info['price'] = 0.0
        
        if not info.get('description'):
            info['description'] = f"Product: {info['name']}"
        
        if not info.get('category'):
            info['category'] = "Other"
        
        # Create product schema
        product_data = ProductCreate(
            name=info['name'],
            price=Decimal(str(info['price'])),
            description=info['description'],
            category=info['category']
        )
        
        # Create product in database
        product = create_product(db, product_data)
        
        meta = {
            "id": product.id,
            "name": product.name,
            "price": float(product.price),
            "description": product.description,
            "category": product.category
        }
        
        reply = f"✅ Created product '{product.name}' successfully!\n"
        reply += f"Price: ${float(product.price):.2f}\n"
        reply += f"Category: {product.category}\n"
        reply += f"Description: {product.description}"
        
        return reply, meta
        
    except ValueError as e:
        # Handle duplicate product names and other validation errors
        error_msg = str(e)
        if "already exists" in error_msg:
            return (f"❌ A product with that name already exists. Please choose a different name or check the existing products.", None)
        else:
            return (f"❌ Validation error: {error_msg}", None)
        
    except Exception as e:
        return (f"❌ Error creating product: {str(e)}", None)
