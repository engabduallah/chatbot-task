from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class BaseResponse(BaseModel):
    """Base response model with request ID and metadata"""
    request_id: Optional[str] = None
    timestamp: datetime = datetime.utcnow()
    
    
class ErrorResponse(BaseModel):
    """Standard error response format"""
    detail: str
    error_code: Optional[str] = None
    request_id: Optional[str] = None
    timestamp: datetime = datetime.utcnow()


class PaginationMeta(BaseModel):
    """Pagination metadata"""
    page: int
    per_page: int
    total: int
    pages: int
