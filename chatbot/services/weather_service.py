from typing import Optional, Dict, Any
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import ExternalServiceError
from core.utils import normalize_city_name, safe_get
from schemas.weather import WeatherResponse


class WeatherService:
    """Service for retrieving weather information from OpenWeatherMap"""
    
    def __init__(self):
        self.api_key = settings.OPENWEATHER_API_KEY
        self.base_url = "https://api.openweathermap.org/data/2.5"
        
        if not self.api_key:
            logger.warning("OpenWeatherMap API key not configured")
    
    async def get_current_weather(self, city: str) -> Dict[str, Any]:
        """Get current weather for a city"""
        if not self.api_key:
            raise ExternalServiceError(
                "OpenWeatherMap API key not configured",
                error_code="MISSING_API_KEY"
            )
        
        try:
            normalized_city = normalize_city_name(city)
            
            url = f"{self.base_url}/weather"
            params = {
                "q": normalized_city,
                "appid": self.api_key,
                "units": "metric"  # Always use metric
            }
            
            async with HTTPClientWithRetry(timeout=10) as client:
                response = await client.get(url, params=params)
                
                if response.status_code == 401:
                    raise ExternalServiceError(
                        "Invalid OpenWeatherMap API key",
                        error_code="INVALID_API_KEY"
                    )
                elif response.status_code == 404:
                    raise ExternalServiceError(
                        f"City '{city}' not found",
                        error_code="CITY_NOT_FOUND"
                    )
                elif response.status_code == 429:
                    raise ExternalServiceError(
                        "OpenWeatherMap rate limit exceeded",
                        error_code="RATE_LIMIT"
                    )
                elif response.status_code != 200:
                    raise ExternalServiceError(
                        f"OpenWeatherMap API error: {response.status_code}",
                        error_code="API_ERROR"
                    )
                
                data = response.json()
                return self._parse_weather_response(data)
                
        except ExternalServiceError:
            raise
        except Exception as e:
            logger.error(f"Weather service error for {city}: {str(e)}")
            raise ExternalServiceError(
                f"Failed to retrieve weather data: {str(e)}",
                error_code="WEATHER_ERROR"
            )
    
    def _parse_weather_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse OpenWeatherMap API response"""
        try:
            # Extract main weather info
            main = data.get("main", {})
            weather_list = data.get("weather", [{}])
            weather = weather_list[0] if weather_list else {}
            wind = data.get("wind", {})
            sys = data.get("sys", {})
            
            return {
                "city": safe_get(data, "name", "Unknown"),
                "country": safe_get(sys, "country"),
                "temperature": safe_get(main, "temp", 0.0),
                "feels_like": safe_get(main, "feels_like", 0.0),
                "condition": safe_get(weather, "main", "Unknown"),
                "description": safe_get(weather, "description"),
                "humidity": safe_get(main, "humidity", 0),
                "wind_speed": safe_get(wind, "speed", 0.0),
                "wind_direction": safe_get(wind, "deg"),
                "pressure": safe_get(main, "pressure"),
                "visibility": safe_get(data, "visibility", 0) / 1000 if data.get("visibility") else None  # Convert to km
            }
            
        except Exception as e:
            logger.error(f"Failed to parse weather response: {str(e)}")
            raise ExternalServiceError(
                f"Failed to parse weather data: {str(e)}",
                error_code="PARSE_ERROR"
            )
    
    def is_available(self) -> bool:
        """Check if weather service is available"""
        return bool(self.api_key)
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "provider": "openweathermap",
            "available": self.is_available(),
            "base_url": self.base_url
        }


# Global service instance
_weather_service: Optional[WeatherService] = None


def get_weather_service() -> WeatherService:
    """Get or create the global weather service"""
    global _weather_service
    
    if _weather_service is None:
        _weather_service = WeatherService()
    
    return _weather_service


async def get_current_weather(city: str) -> WeatherResponse:
    """Convenience function to get current weather"""
    service = get_weather_service()
    return await service.get_current_weather(city)


# Legacy function for backward compatibility
async def get_current_weather_legacy(city: str) -> dict:
    """Legacy function that returns dict format"""
    try:
        weather = await get_current_weather(city)
        return {
            "city": weather.city,
            "temp_c": weather.temperature,
            "desc": weather.description,
            "humidity": weather.humidity,
        }
    except Exception as e:
        logger.error(f"Legacy weather function error: {str(e)}")
        raise RuntimeError(str(e))
