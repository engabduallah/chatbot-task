# chatbot/core/database.py

from __future__ import annotations
from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, declarative_base
from fastapi import HTTPException
import logging

from core import config

logger = logging.getLogger(__name__)

metadata = MetaData(schema=config.settings.DB_SCHEMA_NAME)
Base = declarative_base(metadata=metadata)

# Create the SQLAlchemy engine (lazy initialization)
engine = None
SessionLocal = None


def init_db():
    """
    Initializes the database by creating all tables.
    This is called lazily when needed.
    """
    global engine, SessionLocal
    
    if engine is None:
        try:
            logger.info("Initializing database connection...")
            engine = create_engine(
                config.settings.DATABASE_URL,
                pool_pre_ping=True,
                pool_size=20,
                max_overflow=0,
            )
            
            # Create a configured "Session" class
            SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=engine
            )
            
            # Create tables
            Base.metadata.create_all(bind=engine)
            logger.info("Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            # Don't raise here - let the application start without DB
            pass


def get_db_session():
    """
    Provides a SQLAlchemy session for database interactions.
    """
    # Initialize DB lazily
    if engine is None:
        init_db()
    
    if SessionLocal is None:
        logger.error("Database not available")
        raise HTTPException(status_code=503, detail="Database service unavailable")
    
    db = None
    try:
        db = SessionLocal()
        yield db
    except Exception as e:
        logger.exception(f"Database session error: {e}")
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        if db:
            db.close()


def check_db_health() -> dict:
    """
    Check database health status.
    
    Returns:
        Dictionary with health status
    """
    try:
        if engine is None:
            init_db()
            
        if engine is None:
            return {"status": "unhealthy", "error": "Database not initialized"}
            
        # Test connection
        with engine.connect() as conn:
            conn.execute("SELECT 1")
            
        return {"status": "healthy", "connection": "active"}
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}