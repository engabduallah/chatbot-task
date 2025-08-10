import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from core.logger import logger
from core.config import settings
from services.vector.upstash_index import UpstashVectorIndex
from typing import Dict, Any


# Global state for storing initialized services
app_state: Dict[str, Any] = {}


async def initialize_vector_indices():
    """Initialize vector indices with intent exemplars"""
    try:
        logger.info("Initializing vector indices...")
        
        # Initialize Upstash vector index
        vector_index = UpstashVectorIndex()
        app_state["vector_index"] = vector_index
        
        # Check if intent exemplars already exist
        existing_intents = await vector_index.query_namespace(
            namespace=settings.VECTOR_INDEX_INTENTS,
            vector=[0.0] * 1024,  # Dummy vector for existence check
            top_k=1
        )
        
        if not existing_intents:
            logger.info("Loading intent exemplars...")
            
            # Define intent exemplars for routing
            intent_exemplars = [
                # City and Weather intents
                {
                    "id": "city_1",
                    "text": "Tell me about Paris",
                    "intent": "city_weather",
                    "metadata": {"type": "city", "domain": "geography"}
                },
                {
                    "id": "city_2", 
                    "text": "What's the weather in London?",
                    "intent": "city_weather",
                    "metadata": {"type": "weather", "domain": "geography"}
                },
                {
                    "id": "city_3",
                    "text": "Weather forecast for Tokyo",
                    "intent": "city_weather", 
                    "metadata": {"type": "weather", "domain": "geography"}
                },
                {
                    "id": "city_4",
                    "text": "Information about New York City",
                    "intent": "city_weather",
                    "metadata": {"type": "city", "domain": "geography"}
                },
                
                # Research intents
                {
                    "id": "research_1",
                    "text": "Summarize research on machine learning",
                    "intent": "research",
                    "metadata": {"type": "summary", "domain": "research"}
                },
                {
                    "id": "research_2",
                    "text": "Find papers about neural networks",
                    "intent": "research", 
                    "metadata": {"type": "papers", "domain": "research"}
                },
                {
                    "id": "research_3",
                    "text": "What's new in AI research?",
                    "intent": "research",
                    "metadata": {"type": "trends", "domain": "research"}
                },
                {
                    "id": "research_4",
                    "text": "Studies on transformer models",
                    "intent": "research",
                    "metadata": {"type": "papers", "domain": "research"}
                },
                
                # Product intents
                {
                    "id": "product_1",
                    "text": "Show me available products",
                    "intent": "products",
                    "metadata": {"type": "list", "domain": "commerce"}
                },
                {
                    "id": "product_2",
                    "text": "What's the price of the wireless mouse?",
                    "intent": "products",
                    "metadata": {"type": "price", "domain": "commerce"}
                },
                {
                    "id": "product_3",
                    "text": "Tell me about your keyboard products",
                    "intent": "products",
                    "metadata": {"type": "details", "domain": "commerce"}
                },
                {
                    "id": "product_4",
                    "text": "Product information for headphones", 
                    "intent": "products",
                    "metadata": {"type": "details", "domain": "commerce"}
                },
                
                # General chat intents
                {
                    "id": "general_1",
                    "text": "Hello, how are you?",
                    "intent": "general",
                    "metadata": {"type": "greeting", "domain": "chat"}
                },
                {
                    "id": "general_2",
                    "text": "Thank you for your help",
                    "intent": "general",
                    "metadata": {"type": "gratitude", "domain": "chat"}
                },
                {
                    "id": "general_3",
                    "text": "What can you help me with?",
                    "intent": "general",
                    "metadata": {"type": "capabilities", "domain": "chat"}
                }
            ]
            
            # Store exemplars in vector index
            await vector_index.upsert_exemplars(
                namespace=settings.VECTOR_INDEX_INTENTS,
                exemplars=intent_exemplars
            )
            
            logger.info(f"Loaded {len(intent_exemplars)} intent exemplars")
        else:
            logger.info("Intent exemplars already exist")
            
    except Exception as e:
        logger.error(f"Failed to initialize vector indices: {e}")
        # Don't raise - allow app to start even if vector init fails


async def initialize_database():
    """Initialize database connections and validate schema"""
    try:
        logger.info("Initializing database...")
        # Database initialization is handled by the database module
        # Just validate the connection here
        from core.database import engine
        
        # Test connection
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
            
        logger.info("Database connection validated")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise  # Database is critical, so fail startup


async def startup_event():
    """Application startup tasks"""
    logger.info("Starting chatbot service...")
    logger.info(f"Environment: {settings.APP_ENV}")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER}")
    
    # Initialize database
    await initialize_database()
    
    # Initialize vector indices (non-critical)
    await initialize_vector_indices()
    
    logger.info("Chatbot service startup completed")


async def shutdown_event():
    """Application shutdown tasks"""
    logger.info("Shutting down chatbot service...")
    
    # Close vector index connections
    if "vector_index" in app_state:
        try:
            # Upstash is REST-based, no explicit cleanup needed
            logger.info("Vector index cleanup completed")
        except Exception as e:
            logger.warning(f"Error during vector index cleanup: {e}")
    
    # Close database connections
    try:
        from core.database import engine
        engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.warning(f"Error closing database connections: {e}")
    
    logger.info("Chatbot service shutdown completed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context manager"""
    # Startup
    await startup_event()
    
    try:
        yield
    finally:
        # Shutdown
        await shutdown_event()


def get_vector_index() -> UpstashVectorIndex:
    """Get the vector index instance"""
    return app_state.get("vector_index")
