import re
from typing import Optional, Dict, Any
from dataclasses import dataclass
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import ExternalServiceError
from core.utils import clean_html_tags, truncate_text, normalize_city_name
from schemas.city import CityInfoResponse

try:
    import wikipediaapi
    WIKIPEDIA_API_AVAILABLE = True
except ImportError:
    WIKIPEDIA_API_AVAILABLE = False


@dataclass
class CityInfo:
    """Internal city information structure"""
    name: str
    country: Optional[str] = None
    summary: Optional[str] = None
    population: Optional[int] = None
    wikipedia_url: Optional[str] = None
    coordinates: Optional[Dict[str, float]] = None


class CityService:
    """Service for retrieving city information from Wikipedia"""
    
    def __init__(self):
        self.language = getattr(settings, 'WIKIPEDIA_LANGUAGE', 'en')
        self._wiki_client = None
        
        if WIKIPEDIA_API_AVAILABLE:
            try:
                # According to Wikipedia-API 0.8.1, user_agent is the first parameter
                self._wiki_client = wikipediaapi.Wikipedia(
                    user_agent=f"{getattr(settings, 'APP_NAME', 'iDoctor-Chatbot')}/{getattr(settings, 'APP_VERSION', '1.0.0')} (contact@example.com)",
                    language=self.language
                )
            except Exception as e:
                logger.warning(f"Failed to initialize Wikipedia API client: {e}")
                self._wiki_client = None
    
    async def get_city_info(self, city_name: str) -> CityInfoResponse:
        """Get comprehensive city information"""
        try:
            normalized_name = normalize_city_name(city_name)
            
            # Try Wikipedia API first if available
            if self._wiki_client:
                city_info = await self._get_city_info_from_api(normalized_name)
            else:
                city_info = await self._get_city_info_from_rest(normalized_name)
            
            if not city_info:
                # Try alternative search terms
                alternative_names = self._get_alternative_names(normalized_name)
                for alt_name in alternative_names:
                    if self._wiki_client:
                        city_info = await self._get_city_info_from_api(alt_name)
                    else:
                        city_info = await self._get_city_info_from_rest(alt_name)
                    
                    if city_info:
                        break
            
            if not city_info:
                # Return minimal response
                return CityInfoResponse(
                    city=normalized_name,
                    summary=f"Information about {normalized_name} is not available."
                )
            
            return CityInfoResponse(
                city=city_info.name,
                country=city_info.country,
                summary=city_info.summary,
                population=city_info.population,
                wikipedia_url=city_info.wikipedia_url
            )
            
        except Exception as e:
            logger.error(f"Error getting city info for {city_name}: {str(e)}")
            raise ExternalServiceError(
                f"Failed to retrieve city information: {str(e)}",
                error_code="WIKIPEDIA_ERROR"
            )
    
    async def _get_city_info_from_api(self, city_name: str) -> Optional[CityInfo]:
        """Get city info using wikipediaapi library"""
        try:
            page = self._wiki_client.page(city_name)
            
            if not page.exists():
                return None
            
            # Extract basic information
            summary = page.summary
            if not summary and hasattr(page, 'text'):
                # Fallback to first paragraph of full text
                text = page.text or ""
                paragraphs = text.split('\n\n')
                summary = paragraphs[0] if paragraphs else ""
            
            # Clean and truncate summary
            if summary:
                summary = clean_html_tags(summary)
                summary = truncate_text(summary, max_length=500)
            
            # Try to extract additional information from page content
            country = self._extract_country_from_text(page.text or "")
            population = self._extract_population_from_text(page.text or "")
            
            return CityInfo(
                name=page.title,
                country=country,
                summary=summary or f"Information about {city_name} is available on Wikipedia.",
                population=population,
                wikipedia_url=page.fullurl
            )
            
        except Exception as e:
            logger.warning(f"Wikipedia API error for {city_name}: {str(e)}")
            return None
    
    async def _get_city_info_from_rest(self, city_name: str) -> Optional[CityInfo]:
        """Get city info using Wikipedia REST API"""
        try:
            slug = city_name.replace(" ", "_")
            summary_url = f"https://{self.language}.wikipedia.org/api/rest_v1/page/summary/{slug}"
            
            async with HTTPClientWithRetry(timeout=10) as client:
                response = await client.get(summary_url)
                
                if response.status_code == 404:
                    return None
                
                if response.status_code != 200:
                    logger.warning(f"Wikipedia REST API returned {response.status_code} for {city_name}")
                    return None
                
                data = response.json()
                
                # Extract information from summary response
                title = data.get("title", city_name)
                extract = data.get("extract", "")
                page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
                
                # Try to get more detailed information
                country = None
                population = None
                
                # Get full page content for more details
                if extract:
                    full_info = await self._get_full_page_content(slug)
                    if full_info:
                        country = self._extract_country_from_text(full_info)
                        population = self._extract_population_from_text(full_info)
                
                return CityInfo(
                    name=title,
                    country=country,
                    summary=truncate_text(extract, max_length=500) if extract else f"Information about {city_name} is available on Wikipedia.",
                    population=population,
                    wikipedia_url=page_url
                )
                
        except Exception as e:
            logger.warning(f"Wikipedia REST API error for {city_name}: {str(e)}")
            return None
    
    async def _get_full_page_content(self, slug: str) -> Optional[str]:
        """Get full page content for additional information extraction"""
        try:
            content_url = f"https://{self.language}.wikipedia.org/api/rest_v1/page/html/{slug}"
            
            async with HTTPClientWithRetry(timeout=10) as client:
                response = await client.get(content_url)
                
                if response.status_code == 200:
                    return response.text
                
        except Exception as e:
            logger.debug(f"Failed to get full page content for {slug}: {str(e)}")
        
        return None
    
    def _extract_country_from_text(self, text: str) -> Optional[str]:
        """Extract country information from page text"""
        if not text:
            return None
        
        # Common patterns for country extraction
        patterns = [
            r'is a city in ([A-Z][a-zA-Z\s]+)',
            r'is located in ([A-Z][a-zA-Z\s]+)',
            r'capital of ([A-Z][a-zA-Z\s]+)',
            r',\s*([A-Z][a-zA-Z\s]+)\s*\.',
            r'in\s+([A-Z][a-zA-Z\s]+)(?:\s*,|\s*\.|\s*\)|$)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text[:1000])  # Search in first 1000 chars
            if match:
                country = match.group(1).strip()
                # Filter out common non-country terms
                if country and not any(term in country.lower() for term in ['the', 'state', 'province', 'region', 'district']):
                    return country
        
        return None
    
    def _extract_population_from_text(self, text: str) -> Optional[int]:
        """Extract population information from page text"""
        if not text:
            return None
        
        # Patterns for population extraction
        patterns = [
            r'population of (?:approximately |about |over |around )?([0-9,]+)',
            r'([0-9,]+) inhabitants',
            r'([0-9,]+) people',
            r'population:\s*([0-9,]+)',
            r'population.*?([0-9,]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text[:2000], re.IGNORECASE)
            for match in matches:
                try:
                    # Clean up the number (remove commas)
                    pop_str = match.replace(',', '')
                    population = int(pop_str)
                    
                    # Sanity check: reasonable population range for a city
                    if 1000 <= population <= 50000000:
                        return population
                except ValueError:
                    continue
        
        return None
    
    def _get_alternative_names(self, city_name: str) -> list[str]:
        """Get alternative search terms for a city"""
        alternatives = []
        
        # Add common variations
        if " " in city_name:
            # Try without spaces
            alternatives.append(city_name.replace(" ", ""))
            # Try with different separators
            alternatives.append(city_name.replace(" ", "-"))
        
        # Add common city name patterns
        if not city_name.lower().endswith("city"):
            alternatives.append(f"{city_name} City")
        
        # Add state/country combinations for common US cities
        us_city_mappings = {
            "New York": "New York City",
            "Los Angeles": "Los Angeles, California",
            "San Francisco": "San Francisco, California",
            "Washington": "Washington, D.C."
        }
        
        if city_name in us_city_mappings:
            alternatives.append(us_city_mappings[city_name])
        
        return alternatives


# Global service instance
_city_service: Optional[CityService] = None


def get_city_service() -> CityService:
    """Get or create the global city service"""
    global _city_service
    
    if _city_service is None:
        _city_service = CityService()
    
    return _city_service


async def get_city_info(city_name: str) -> CityInfoResponse:
    """Convenience function to get city information"""
    service = get_city_service()
    return await service.get_city_info(city_name)
