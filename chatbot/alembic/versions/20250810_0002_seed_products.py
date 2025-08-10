"""seed comprehensive sample products

Revision ID: 0002
Revises: 0001
Create Date: 2025-08-10 18:20:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from datetime import datetime

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels = None
depends_on = None

def upgrade():
    """Add comprehensive sample products for testing and demo"""
    
    # Sample products with categories for better organization
    sample_products = [
        # Electronics
        {"name": "iPhone 15 Pro", "price": 1199.00, "category": "Electronics", 
         "description": "Latest Apple smartphone with titanium design, A17 Pro chip, and professional camera system."},
        {"name": "Samsung Galaxy S24 Ultra", "price": 1299.00, "category": "Electronics", 
         "description": "Premium Android smartphone with S Pen, advanced AI features, and exceptional camera quality."},
        {"name": "Google Pixel 8", "price": 699.00, "category": "Electronics", 
         "description": "Google's flagship phone with pure Android experience and computational photography."},
        {"name": "MacBook Air M3", "price": 1399.00, "category": "Electronics", 
         "description": "Ultra-thin laptop with Apple M3 chip, 18-hour battery life, and stunning Retina display."},
        {"name": "Dell XPS 13", "price": 999.00, "category": "Electronics", 
         "description": "Premium ultrabook with InfinityEdge display and 11th gen Intel processors."},
        {"name": "iPad Pro 12.9", "price": 1099.00, "category": "Electronics", 
         "description": "Professional tablet with M2 chip, Liquid Retina XDR display, and Apple Pencil support."},
        {"name": "AirPods Pro 2", "price": 249.00, "category": "Electronics", 
         "description": "Wireless earbuds with active noise cancellation and spatial audio."},
        {"name": "Sony WH-1000XM5", "price": 399.00, "category": "Electronics", 
         "description": "Industry-leading noise canceling headphones with 30-hour battery life."},
        
        # Health & Medical
        {"name": "Digital Blood Pressure Monitor", "price": 89.99, "category": "Health", 
         "description": "Automatic upper arm blood pressure monitor with large display and memory storage."},
        {"name": "Pulse Oximeter", "price": 29.99, "category": "Health", 
         "description": "Fingertip pulse oximeter for measuring blood oxygen saturation and heart rate."},
        {"name": "Digital Thermometer", "price": 19.99, "category": "Health", 
         "description": "Fast and accurate digital thermometer with fever alarm and flexible tip."},
        {"name": "Fitness Tracker", "price": 149.99, "category": "Health", 
         "description": "Advanced fitness tracker with heart rate monitoring, sleep tracking, and GPS."},
        {"name": "Smart Scale", "price": 59.99, "category": "Health", 
         "description": "Body composition scale that measures weight, BMI, body fat, and muscle mass."},
        {"name": "First Aid Kit", "price": 39.99, "category": "Health", 
         "description": "Comprehensive first aid kit with bandages, antiseptics, and emergency supplies."},
        
        # Home & Living
        {"name": "Smart Home Hub", "price": 129.99, "category": "Home", 
         "description": "Central hub for controlling smart home devices with voice assistant integration."},
        {"name": "Robot Vacuum", "price": 299.99, "category": "Home", 
         "description": "Smart robot vacuum with mapping technology and app control."},
        {"name": "Air Purifier", "price": 199.99, "category": "Home", 
         "description": "HEPA air purifier with smart sensors and real-time air quality monitoring."},
        {"name": "Smart Thermostat", "price": 179.99, "category": "Home", 
         "description": "Learning thermostat that adapts to your schedule and saves energy."},
        {"name": "LED Smart Bulbs (4-pack)", "price": 49.99, "category": "Home", 
         "description": "Color-changing smart bulbs controllable via smartphone app."},
        
        # Books & Education
        {"name": "The AI Revolution", "price": 24.99, "category": "Books", 
         "description": "Comprehensive guide to artificial intelligence and its impact on society."},
        {"name": "Python Programming Bible", "price": 39.99, "category": "Books", 
         "description": "Complete guide to Python programming from beginner to advanced level."},
        {"name": "Data Science Handbook", "price": 49.99, "category": "Books", 
         "description": "Essential tools and techniques for data scientists and analysts."},
        {"name": "Machine Learning Fundamentals", "price": 34.99, "category": "Books", 
         "description": "Introduction to machine learning concepts and practical applications."},
        
        # Sports & Fitness
        {"name": "Yoga Mat Premium", "price": 79.99, "category": "Sports", 
         "description": "Non-slip eco-friendly yoga mat with excellent cushioning and durability."},
        {"name": "Resistance Bands Set", "price": 29.99, "category": "Sports", 
         "description": "Complete set of resistance bands for strength training and rehabilitation."},
        {"name": "Dumbbell Set", "price": 199.99, "category": "Sports", 
         "description": "Adjustable dumbbell set with quick-change weight system."},
        {"name": "Wireless Earbuds Sport", "price": 89.99, "category": "Sports", 
         "description": "Sweat-resistant wireless earbuds designed for athletic activities."}
    ]
    
    # Insert products using bulk insert for better performance
    conn = op.get_bind()
    
    # First, clear any existing demo products to avoid conflicts
    conn.execute(sa.text("""
        DELETE FROM chatbotdevelop.products 
        WHERE description LIKE '%demo%' OR description LIKE '%sample%' OR name IN (
            'iPhone 15', 'Galaxy S24', 'Pixel 9'
        )
    """))
    
    # Insert new comprehensive sample data
    for product in sample_products:
        conn.execute(sa.text("""
            INSERT INTO chatbotdevelop.products (name, price, description, category, created_at, updated_at)
            VALUES (:name, :price, :description, :category, :created_at, :updated_at)
            ON CONFLICT (name) DO UPDATE SET
                price = EXCLUDED.price,
                description = EXCLUDED.description,
                category = EXCLUDED.category,
                updated_at = EXCLUDED.updated_at
        """), {
            **product,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        })


def downgrade():
    """Remove sample products"""
    conn = op.get_bind()
    
    # Remove all products that were added in this migration
    product_names = [
        "iPhone 15 Pro", "Samsung Galaxy S24 Ultra", "Google Pixel 8", "MacBook Air M3", "Dell XPS 13",
        "iPad Pro 12.9", "AirPods Pro 2", "Sony WH-1000XM5", "Digital Blood Pressure Monitor",
        "Pulse Oximeter", "Digital Thermometer", "Fitness Tracker", "Smart Scale", "First Aid Kit",
        "Smart Home Hub", "Robot Vacuum", "Air Purifier", "Smart Thermostat", "LED Smart Bulbs (4-pack)",
        "The AI Revolution", "Python Programming Bible", "Data Science Handbook", "Machine Learning Fundamentals",
        "Yoga Mat Premium", "Resistance Bands Set", "Dumbbell Set", "Wireless Earbuds Sport"
    ]
    
    for name in product_names:
        conn.execute(sa.text("DELETE FROM products WHERE name = :name"), {"name": name})
