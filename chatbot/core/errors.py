from typing import Optional, Dict, Any
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from core.logger import logger, get_request_id
import traceback


class ChatbotException(Exception):
    """Base exception for chatbot errors"""
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class ExternalServiceError(ChatbotException):
    """Exception for external service failures"""
    pass


class VectorIndexError(ChatbotException):
    """Exception for vector index operations"""
    pass


class LLMProviderError(ChatbotException):
    """Exception for LLM provider issues"""
    pass


class DatabaseError(ChatbotException):
    """Exception for database operations"""
    pass


class ValidationError(ChatbotException):
    """Exception for input validation errors"""
    pass


def create_error_response(
    status_code: int,
    message: str,
    error_code: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> JSONResponse:
    """Create standardized error response"""
    
    error_data = {
        "detail": message,
        "request_id": get_request_id(),
        "timestamp": "2025-01-10T12:00:00Z"  # Will be set by response model
    }
    
    if error_code:
        error_data["error_code"] = error_code
        
    if details:
        error_data["details"] = details
    
    return JSONResponse(
        status_code=status_code,
        content=error_data
    )


async def chatbot_exception_handler(request: Request, exc: ChatbotException) -> JSONResponse:
    """Handler for custom chatbot exceptions"""
    logger.error(
        f"Chatbot error: {exc.message}",
        extra={
            "error_code": exc.error_code,
            "details": exc.details,
            "path": str(request.url)
        }
    )
    
    # Map to appropriate HTTP status codes
    status_map = {
        ExternalServiceError: 502,
        VectorIndexError: 503,
        LLMProviderError: 502,
        DatabaseError: 500,
        ValidationError: 422
    }
    
    status_code = status_map.get(type(exc), 500)
    
    return create_error_response(
        status_code=status_code,
        message=exc.message,
        error_code=exc.error_code,
        details=exc.details
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handler for FastAPI HTTP exceptions"""
    logger.warning(
        f"HTTP error {exc.status_code}: {exc.detail}",
        extra={
            "status_code": exc.status_code,
            "path": str(request.url)
        }
    )
    
    return create_error_response(
        status_code=exc.status_code,
        message=str(exc.detail),
        error_code="HTTP_ERROR"
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handler for unexpected exceptions"""
    logger.error(
        f"Unexpected error: {str(exc)}",
        extra={
            "exception_type": type(exc).__name__,
            "traceback": traceback.format_exc(),
            "path": str(request.url)
        }
    )
    
    # Don't expose internal errors in production
    from core.config import settings
    
    if settings.APP_ENV == "development":
        message = f"Internal server error: {str(exc)}"
        details = {"traceback": traceback.format_exc()}
    else:
        message = "An internal server error occurred"
        details = None
    
    return create_error_response(
        status_code=500,
        message=message,
        error_code="INTERNAL_ERROR",
        details=details
    )
