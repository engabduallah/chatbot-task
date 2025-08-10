from __future__ import annotations
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import logging

from schemas.weather import WeatherRequest, WeatherResponse, ForecastRequest, ForecastResponse
from schemas.common import BaseResponse
from services.weather_service import WeatherService


logger = logging.getLogger(__name__)
router = APIRouter()


async def get_weather_service() -> WeatherService:
    """Dependency to get weather service instance."""
    return WeatherService()


@router.post("/current", response_model=WeatherResponse)
async def get_current_weather(
    request: WeatherRequest,
    weather_service: WeatherService = Depends(get_weather_service)
) -> WeatherResponse:
    """
    Get current weather information for a location.
    
    Args:
        request: Weather request with location details
        
    Returns:
        Current weather data including temperature, conditions, etc.
        
    Raises:
        HTTPException: If location not found or service error
    """
    try:
        logger.info(f"Getting current weather for: {request.location}")
        result = await weather_service.get_current_weather(
            location=request.location,
            country_code=request.country_code,
            units=request.units
        )
        
        return WeatherResponse(
            success=True,
            message="Current weather retrieved successfully",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"Location not found: {request.location} - {e}")
        raise HTTPException(status_code=404, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error getting weather for {request.location}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve weather information")


@router.post("/forecast", response_model=ForecastResponse)
async def get_weather_forecast(
    request: ForecastRequest,
    weather_service: WeatherService = Depends(get_weather_service)
) -> ForecastResponse:
    """
    Get weather forecast for a location.
    
    Args:
        request: Forecast request with location and days
        
    Returns:
        Weather forecast data for specified number of days
        
    Raises:
        HTTPException: If location not found or service error
    """
    try:
        logger.info(f"Getting forecast for: {request.location}, days: {request.days}")
        result = await weather_service.get_forecast(
            location=request.location,
            days=request.days,
            country_code=request.country_code,
            units=request.units
        )
        
        return ForecastResponse(
            success=True,
            message=f"Weather forecast for {request.days} days retrieved successfully",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"Location not found for forecast: {request.location} - {e}")
        raise HTTPException(status_code=404, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error getting forecast for {request.location}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve weather forecast")


@router.get("/current/{location}")
async def get_weather_by_location(
    location: str,
    country_code: Optional[str] = None,
    units: str = "metric",
    weather_service: WeatherService = Depends(get_weather_service)
) -> WeatherResponse:
    """
    Get current weather by location (GET endpoint for simple queries).
    
    Args:
        location: Location name
        country_code: Optional ISO 3166 country code
        units: Temperature units (metric, imperial, kelvin)
        
    Returns:
        Current weather data
        
    Raises:
        HTTPException: If location not found or service error
    """
    try:
        logger.info(f"Getting weather for location: {location}")
        result = await weather_service.get_current_weather(
            location=location,
            country_code=country_code,
            units=units
        )
        
        return WeatherResponse(
            success=True,
            message="Current weather retrieved successfully",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"Location not found: {location} - {e}")
        raise HTTPException(status_code=404, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error getting weather for {location}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve weather information")


@router.get("/health")
async def health_check() -> BaseResponse:
    """Health check endpoint for weather service."""
    return BaseResponse(
        success=True,
        message="Weather service is healthy",
        data={"service": "weather", "status": "ok"}
    )
