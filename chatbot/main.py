import os
from dotenv import load_dotenv

# Load your .env so cfg.settings.DATABASE_URL, etc. are available
load_dotenv()

############################################################################
from core import config
from core.logger import logger
from endpoints import routers
# ONLY ABOVE THIS LINE IS ALLOWED TO BE CHANGED
#############################################################################

from fastapi import  FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import sys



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

async def log_requests(request: Request, call_next):
    """
    Logs incoming HTTP requests and their responses.

    :param request: The incoming HTTP request.
    :param call_next: The next middleware or route handler.
    :return: The HTTP response.
    """
    # logger.info(f"Incoming request: {request.method} {request.url}")
    try:
        response = await call_next(request)
    except Exception as e:
        logger.exception(f"Error processing request: {e}")
        raise e
    # logger.info(f"Response status: {response.status_code}")
    return response

async def catch_body_parsing_errors(request: Request, call_next):
    """
    Catches and logs errors that occur during request body parsing.

    :param request: The incoming HTTP request.
    :param call_next: The next middleware or route handler.
    :return: The HTTP response or error message.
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

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    """Serve the main chatbot UI"""
    ui_path = os.path.join(os.path.dirname(__file__), "ui", "index.html")
    if os.path.exists(ui_path):
        with open(ui_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>UI not found</h1>", status_code=404)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": config.settings.APP_TITLE,
        "version": config.settings.APP_VERSION
    }

@app.get("/health/comprehensive")
async def comprehensive_health():
    """Comprehensive health check of all dependencies"""
    from services.health_service import comprehensive_health_check
    return await comprehensive_health_check()


@app.get("/health/database")
async def database_health():
    """Database health check"""
    from services.health_service import check_database_health
    return await check_database_health()


@app.get("/health/weather")
async def weather_health():
    """Weather API health check"""
    from services.health_service import check_weather_api_health
    return await check_weather_api_health()


@app.get("/health/research")
async def research_health():
    """Research API health check (without querying to avoid rate limits)"""
    from services.health_service import check_research_api_health
    return await check_research_api_health()


@app.get("/health/city")
async def city_health():
    """City/Wikipedia API health check"""
    from services.health_service import check_city_api_health
    return await check_city_api_health()


@app.get("/health/vector")
async def vector_health():
    """Vector database health check"""
    from services.health_service import check_vector_db_health
    return await check_vector_db_health()


@app.exception_handler(500)
async def internal_server_error_handler(request: Request, exc: Exception):
    """Handle internal server errors"""
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )



# Add middleware
app.middleware("http")(log_requests)
app.middleware("http")(catch_body_parsing_errors)

# Mount static files for any additional UI assets
try:
    ui_static_path = os.path.join(os.path.dirname(__file__), "ui", "static")
    if os.path.exists(ui_static_path):
        app.mount("/static", StaticFiles(directory=ui_static_path), name="static")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")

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