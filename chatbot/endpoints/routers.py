from fastapi import APIRouter
from endpoints import chat, products, city, weather, research


api_router = APIRouter()

# Include routers from Chatbot Service
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(city.router, prefix="/city", tags=["city"])
api_router.include_router(weather.router, prefix="/weather", tags=["weather"])
api_router.include_router(research.router, prefix="/research", tags=["research"])
