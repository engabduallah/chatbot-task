from typing import Dict, Any, Optional
import asyncio
import logging
from datetime import datetime

from sqlalchemy.orm import Session
from core.config import settings
from core.database import get_db_session
from core.intent import classify_intent
from services.weather_service import WeatherService
from services.city_service import CityService
from services.research_service import ResearchService

logger = logging.getLogger(__name__)


async def check_database_health() -> Dict[str, Any]:
    """Check database connection and schema"""
    try:
        from sqlalchemy import text
        
        db_gen = get_db_session()
        db: Session = next(db_gen)
        
        # Test basic query
        result = db.execute(text("SELECT 1 as test"))
        test_value = result.fetchone()
        
        # Check schema
        schema_check = db.execute(text(f"SELECT schema_name FROM information_schema.schemata WHERE schema_name = '{settings.DB_SCHEMA_NAME}'"))
        schema_exists = schema_check.fetchone() is not None
        
        db.close()
        
        return {
            "status": "healthy",
            "schema_exists": schema_exists,
            "schema_name": settings.DB_SCHEMA_NAME,
            "test_query": test_value[0] if test_value else None
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_weather_api_health() -> Dict[str, Any]:
    """Check OpenWeatherMap API connectivity"""
    try:
        if not settings.OPENWEATHER_API_KEY:
            return {
                "status": "not_configured",
                "error": "API key not set"
            }
        
        weather_service = WeatherService()
        # Test with a common city
        result = await weather_service.get_current_weather("London")
        
        return {
            "status": "healthy",
            "test_location": result.get("city", "Unknown"),
            "temperature": result.get("temperature", 0),
            "api_responsive": True
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_research_api_health() -> Dict[str, Any]:
    """Check Semantic Scholar API connectivity using their status endpoint"""
    try:
        import httpx
        
        # Use the official status endpoint to check API health
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://status.api.semanticscholar.org/uptime",
                timeout=15
            )
            
            if response.status_code == 200:
                # Try to parse the response to get status info
                try:
                    status_data = response.json()
                    # The status endpoint returns uptime information
                    return {
                        "status": "healthy",
                        "api_responsive": True,
                        "uptime_data": status_data,
                        "note": "Official status endpoint check (no query to preserve rate limits)"
                    }
                except:
                    # Even if we can't parse JSON, a 200 response means the API is up
                    return {
                        "status": "healthy",
                        "api_responsive": True,
                        "note": "Official status endpoint responding (no query to preserve rate limits)"
                    }
            else:
                return {
                    "status": "unhealthy",
                    "error": f"Status endpoint returned HTTP {response.status_code}: {response.text[:100]}"
                }
                
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_city_api_health() -> Dict[str, Any]:
    """Check city information API connectivity"""
    try:
        city_service = CityService()
        # Test with a common city
        result = await city_service.get_city_info("Paris")
        
        return {
            "status": "healthy",
            "test_city": result.city if hasattr(result, 'city') else str(result),
            "api_responsive": True
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_vector_db_health() -> Dict[str, Any]:
    """Check Upstash Vector Database connectivity"""
    try:
        if not all([settings.UPSTASH_VECTOR_REST_URL, settings.UPSTASH_VECTOR_REST_TOKEN]):
            return {
                "status": "not_configured",
                "error": "Vector DB credentials not set"
            }
        
        import httpx
        
        headers = {
            "Authorization": f"Bearer {settings.UPSTASH_VECTOR_REST_TOKEN}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            # Test connection with info endpoint
            response = await client.get(
                f"{settings.UPSTASH_VECTOR_REST_URL}/info",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "healthy",
                    "dimension": data.get("dimension"),
                    "metric": data.get("metric"),
                    "api_responsive": True
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_intent_classifier_health() -> Dict[str, Any]:
    """Check intent classification functionality"""
    try:
        # Test various intents
        test_cases = [
            ("hello", "greet"),
            ("weather in London", "weather"),
            ("tell me about Tokyo", "city_info"),
            ("research about AI", "research"),
            ("show products", "product")
        ]
        
        results = []
        for text, expected in test_cases:
            result = classify_intent(text)
            results.append({
                "input": text,
                "detected": result.intent,
                "expected": expected,
                "confidence": result.confidence,
                "correct": result.intent == expected
            })
        
        accuracy = sum(1 for r in results if r["correct"]) / len(results)
        
        return {
            "status": "healthy" if accuracy >= 0.8 else "degraded",
            "accuracy": accuracy,
            "test_results": results
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_llm_health() -> Dict[str, Any]:
    """Check LLM provider connectivity"""
    try:
        from services.llm.provider_factory import LLMProviderFactory
        
        factory = LLMProviderFactory()
        provider = factory.create_client()
        
        # Test with simple prompt - check for the correct method name
        if hasattr(provider, 'generate_response'):
            response = await provider.generate_response("Hello, are you working?")
            response_text = response.content if hasattr(response, 'content') else str(response)
        elif hasattr(provider, 'chat'):
            response = await provider.chat("Hello, are you working?")
            response_text = response.content if hasattr(response, 'content') else str(response)
        else:
            response_text = "No compatible method found"
        
        return {
            "status": "healthy",
            "provider": settings.LLM_PROVIDER,
            "response_length": len(response_text),
            "api_responsive": True
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "provider": settings.LLM_PROVIDER,
            "error": str(e)
        }


async def comprehensive_health_check() -> Dict[str, Any]:
    """Run comprehensive health check of all system components"""
    
    start_time = datetime.utcnow()
    
    # Run all health checks concurrently
    tasks = {
        "database": check_database_health(),
        "weather_api": check_weather_api_health(),
        "research_api": check_research_api_health(),
        "city_api": check_city_api_health(),
        "vector_db": check_vector_db_health(),
        "intent_classifier": check_intent_classifier_health(),
        "llm": check_llm_health()
    }
    
    # Execute all checks with timeout
    try:
        results = await asyncio.wait_for(
            asyncio.gather(*[tasks[key] for key in tasks.keys()], return_exceptions=True),
            timeout=30
        )
        
        # Combine results
        health_data = {}
        for i, key in enumerate(tasks.keys()):
            if isinstance(results[i], Exception):
                health_data[key] = {
                    "status": "error",
                    "error": str(results[i])
                }
            else:
                health_data[key] = results[i]
    
    except asyncio.TimeoutError:
        health_data = {key: {"status": "timeout", "error": "Health check timed out"} for key in tasks.keys()}
    
    # Calculate overall status
    statuses = [component.get("status", "unknown") for component in health_data.values()]
    
    if all(status == "healthy" for status in statuses):
        overall_status = "healthy"
    elif any(status in ["unhealthy", "error", "timeout"] for status in statuses):
        overall_status = "unhealthy"
    else:
        overall_status = "degraded"
    
    end_time = datetime.utcnow()
    duration = (end_time - start_time).total_seconds()
    
    return {
        "overall_status": overall_status,
        "timestamp": start_time.isoformat(),
        "duration_seconds": duration,
        "components": health_data,
        "summary": {
            "healthy": sum(1 for s in statuses if s == "healthy"),
            "degraded": sum(1 for s in statuses if s == "degraded"),
            "unhealthy": sum(1 for s in statuses if s in ["unhealthy", "error", "timeout"]),
            "not_configured": sum(1 for s in statuses if s == "not_configured"),
            "total": len(statuses)
        }
    }
