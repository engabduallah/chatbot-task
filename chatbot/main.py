"""
Multi-Domain Chatbot Backend API

A professional FastAPI application providing AI-powered chat services
with support for weather, research, city information, and product management.

Features:
- Multi-domain intent classification
- Real-time weather data
- Academic research via Semantic Scholar
- Wikipedia city information
- Product catalog management
- Vector database integration
- Comprehensive health monitoring
"""

import os
import sys
from typing import Dict, Any

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

# Load environment variables before importing app modules
load_dotenv()

# Internal imports
from core import config
from core.logger import logger
from endpoints import routers
from services.health_service import (
    comprehensive_health_check,
    check_database_health,
    check_weather_api_health,
    check_research_api_health,
    check_city_api_health,
    check_vector_db_health
)


# FastAPI Application Configuration
app = FastAPI(
    title=config.settings.APP_TITLE,
    description=config.settings.APP_DESCRIPTION,
    version=config.settings.APP_VERSION,
    docs_url="/api/v1/api-docs",
    redoc_url="/api/v1/api-redocs",
    openapi_url="/api/v1/openapi.json"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware
async def log_requests(request: Request, call_next) -> JSONResponse:
    """
    Middleware to log incoming HTTP requests and their responses.
    
    Args:
        request: The incoming HTTP request
        call_next: The next middleware or route handler
        
    Returns:
        The HTTP response
    """
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        logger.error(f"Request failed: {request.method} {request.url} - {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )


async def catch_body_parsing_errors(request: Request, call_next) -> JSONResponse:
    """
    Middleware to handle body parsing errors gracefully.
    
    Args:
        request: The incoming HTTP request
        call_next: The next middleware or route handler
        
    Returns:
        The HTTP response or error response for parsing failures
    """
    try:
        response = await call_next(request)
        return response
    except HTTPException as he:
        # Re-raise HTTPExceptions to preserve status codes and details
        raise he
    except Exception as e:
        logger.exception(f"Error parsing request body: {e}")
        return JSONResponse(
            status_code=400,
            content={"detail": "There was an error parsing the body"},
        )


# Register middleware
app.middleware("http")(log_requests)
app.middleware("http")(catch_body_parsing_errors)


# Routes
@app.get("/", response_class=HTMLResponse)
async def serve_ui() -> HTMLResponse:
    """Serve the main chatbot UI"""
    ui_path = os.path.join(os.path.dirname(__file__), "ui", "index.html")
    if os.path.exists(ui_path):
        with open(ui_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>UI not found</h1>", status_code=404)


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "service": config.settings.APP_TITLE,
        "version": config.settings.APP_VERSION
    }


@app.get("/health/comprehensive")
async def comprehensive_health() -> Dict[str, Any]:
    """Comprehensive health check of all dependencies"""
    return await comprehensive_health_check()


@app.get("/health/database")
async def database_health() -> Dict[str, Any]:
    """Database health check"""
    return await check_database_health()


@app.get("/health/weather")
async def weather_health() -> Dict[str, Any]:
    """Weather API health check"""
    return await check_weather_api_health()


@app.get("/health/research")
async def research_health() -> Dict[str, Any]:
    """Research API health check (connectivity only)"""
    return await check_research_api_health()


@app.get("/health/city")
async def city_health() -> Dict[str, Any]:
    """City/Wikipedia API health check"""
    return await check_city_api_health()


@app.get("/health/vector")
async def vector_health() -> Dict[str, Any]:
    """Vector database health check"""
    return await check_vector_db_health()


@app.exception_handler(500)
async def internal_server_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle internal server errors"""
    logger.exception(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )


# Mount static files for UI assets
try:
    ui_static_path = os.path.join(os.path.dirname(__file__), "ui", "static")
    if os.path.exists(ui_static_path):
        app.mount("/static", StaticFiles(directory=ui_static_path), name="static")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")

# Include API routes
app.include_router(routers.api_router, prefix="/api/v1")


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=config.settings.SERVER_HOST,
        port=config.settings.SERVER_PORT,
        reload=False,
        reload_dirs=[os.path.dirname(os.path.abspath(__file__))],
        reload_excludes=[
            "*/.git/*",
            "*/__pycache__/*",
            "*.pyc",
            "*/.pytest_cache/*",
            "*/.vscode/*",
            "*/.idea/*"
        ],
        reload_delay=1,
        reload_includes=["*.py", "*.html", "*.css", "*.js"]
    )
