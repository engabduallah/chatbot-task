from pydantic import BaseModel, Field
from typing import Optional, List
from .common import BaseResponse


class WeatherRequest(BaseModel):
    """Request model for current weather"""
    location: str = Field(..., description="Location name (city, city,country, etc.)")
    country_code: Optional[str] = Field(None, description="ISO 3166 country code")
    units: str = Field("metric", description="Temperature units: metric, imperial, kelvin")


class ForecastRequest(BaseModel):
    """Request model for weather forecast"""
    location: str = Field(..., description="Location name (city, city,country, etc.)")
    days: int = Field(5, ge=1, le=7, description="Number of forecast days (1-7)")
    country_code: Optional[str] = Field(None, description="ISO 3166 country code")
    units: str = Field("metric", description="Temperature units: metric, imperial, kelvin")


class WeatherData(BaseModel):
    """Weather data model"""
    location: str
    country: Optional[str] = None
    temperature: float  # Celsius
    feels_like: float  # Celsius
    condition: str
    description: Optional[str] = None
    humidity: int  # Percentage
    wind_speed: float  # m/s
    wind_direction: Optional[int] = None  # degrees
    pressure: Optional[float] = None  # hPa
    visibility: Optional[float] = None  # km
    timestamp: Optional[str] = None
    
    class Config:
        from_attributes = True


class ForecastDay(BaseModel):
    """Single day forecast model"""
    date: str
    temperature_max: float
    temperature_min: float
    condition: str
    description: Optional[str] = None
    humidity: int
    wind_speed: float
    precipitation_chance: Optional[int] = None


class ForecastData(BaseModel):
    """Forecast data model"""
    location: str
    country: Optional[str] = None
    current: WeatherData
    forecast: List[ForecastDay]


class WeatherResponse(BaseResponse):
    """Response model for weather information"""
    pass


class ForecastResponse(BaseResponse):
    """Response model for weather forecast"""
    pass
