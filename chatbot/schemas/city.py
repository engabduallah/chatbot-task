from pydantic import BaseModel, Field
from typing import Optional
from .common import BaseResponse


class CityInfoRequest(BaseModel):
    """Request model for city information"""
    city_name: str = Field(..., description="Name of the city to get information about")


class CityInfo(BaseModel):
    """City information data model"""
    name: str
    country: Optional[str] = None
    summary: Optional[str] = None
    population: Optional[int] = None
    area: Optional[str] = None
    coordinates: Optional[dict] = None
    wikipedia_url: Optional[str] = None
    
    class Config:
        from_attributes = True


class CityInfoResponse(BaseResponse):
    """Response model for city information"""
    city: str = Field(..., description="Name of the city")
    country: Optional[str] = Field(None, description="Country where the city is located")
    summary: Optional[str] = Field(None, description="Brief summary about the city")
    population: Optional[int] = Field(None, description="Population of the city")
    area: Optional[str] = Field(None, description="Area of the city")
    coordinates: Optional[dict] = Field(None, description="Geographic coordinates")
    wikipedia_url: Optional[str] = Field(None, description="Wikipedia URL for the city")
