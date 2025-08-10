from __future__ import annotations
from fastapi import APIRouter, HTTPException, Depends
from typing import List
import logging

from schemas.city import CityInfoRequest, CityInfoResponse
from schemas.common import BaseResponse
from services.city_service import CityService


logger = logging.getLogger(__name__)
router = APIRouter()


async def get_city_service() -> CityService:
    """Dependency to get city service instance."""
    return CityService()


@router.post("/info", response_model=CityInfoResponse)
async def get_city_info(
    request: CityInfoRequest,
    city_service: CityService = Depends(get_city_service)
) -> CityInfoResponse:
    """
    Get comprehensive information about a city.
    
    Args:
        request: City information request with city name
        
    Returns:
        Detailed city information including demographics, geography, etc.
        
    Raises:
        HTTPException: If city not found or service error
    """
    try:
        logger.info(f"Getting city info for: {request.city_name}")
        result = await city_service.get_city_info(request.city_name)
        
        return CityInfoResponse(
            success=True,
            message="City information retrieved successfully",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"City not found: {request.city_name} - {e}")
        raise HTTPException(status_code=404, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error getting city info for {request.city_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve city information")


@router.get("/search/{query}")
async def search_cities(
    query: str,
    limit: int = 5,
    city_service: CityService = Depends(get_city_service)
) -> BaseResponse:
    """
    Search for cities by name or partial name.
    
    Args:
        query: City name or partial name to search
        limit: Maximum number of results to return
        
    Returns:
        List of matching city names
        
    Raises:
        HTTPException: If search fails
    """
    try:
        logger.info(f"Searching cities with query: {query}")
        results = await city_service.search_cities(query, limit=limit)
        
        return BaseResponse(
            success=True,
            message=f"Found {len(results)} cities matching '{query}'",
            data={"cities": results}
        )
        
    except Exception as e:
        logger.error(f"Error searching cities with query '{query}': {e}")
        raise HTTPException(status_code=500, detail="Failed to search cities")


@router.get("/health")
async def health_check() -> BaseResponse:
    """Health check endpoint for city service."""
    return BaseResponse(
        success=True,
        message="City service is healthy",
        data={"service": "city", "status": "ok"}
    )
