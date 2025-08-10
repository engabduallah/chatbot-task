import re
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import hashlib
import uuid


def normalize_city_name(city_name: str) -> str:
    """Normalize city name for consistent lookup"""
    # Remove extra spaces, convert to title case
    normalized = re.sub(r'\s+', ' ', city_name.strip()).title()
    
    # Handle common variations
    replacements = {
        'Nyc': 'New York City',
        'La': 'Los Angeles',
        'Sf': 'San Francisco',
        'Dc': 'Washington DC'
    }
    
    return replacements.get(normalized, normalized)


def extract_temperature_unit(temp_str: str) -> tuple[float, str]:
    """Extract temperature value and unit from string"""
    # Match patterns like "25°C", "77°F", "25 C", "77 F"
    pattern = r'(-?\d+(?:\.\d+)?)\s*°?([CF])?'
    match = re.search(pattern, temp_str.upper())
    
    if match:
        temp = float(match.group(1))
        unit = match.group(2) or 'C'  # Default to Celsius
        return temp, unit
    
    # If no match, assume it's just a number in Celsius
    try:
        return float(temp_str), 'C'
    except ValueError:
        return 0.0, 'C'


def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert Celsius to Fahrenheit"""
    return (celsius * 9/5) + 32


def fahrenheit_to_celsius(fahrenheit: float) -> float:
    """Convert Fahrenheit to Celsius"""
    return (fahrenheit - 32) * 5/9


def format_temperature(temp: float, unit: str = 'C') -> str:
    """Format temperature with appropriate unit"""
    if unit.upper() == 'F':
        return f"{temp:.1f}°F"
    else:
        return f"{temp:.1f}°C"


def clean_html_tags(text: str) -> str:
    """Remove HTML tags from text"""
    if not text:
        return ""
    
    # Simple HTML tag removal
    clean = re.sub(r'<[^>]+>', '', text)
    # Clean up extra whitespace
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean


def truncate_text(text: str, max_length: int = 500, ellipsis: str = "...") -> str:
    """Truncate text to maximum length"""
    if not text or len(text) <= max_length:
        return text
    
    # Try to break at sentence boundaries
    sentences = text.split('.')
    result = ""
    
    for sentence in sentences:
        if len(result + sentence + ".") <= max_length - len(ellipsis):
            result += sentence + "."
        else:
            break
    
    if result:
        return result.rstrip('.') + ellipsis
    else:
        # Fallback to character truncation
        return text[:max_length - len(ellipsis)] + ellipsis


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return str(uuid.uuid4())


def generate_request_id() -> str:
    """Generate a unique request ID"""
    return str(uuid.uuid4())


def hash_text(text: str) -> str:
    """Generate SHA-256 hash of text"""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def utc_now() -> datetime:
    """Get current UTC datetime"""
    return datetime.now(timezone.utc)


def format_duration(seconds: float) -> str:
    """Format duration in human-readable format"""
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    else:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.1f}s"


def extract_keywords(text: str, min_length: int = 3) -> List[str]:
    """Extract keywords from text"""
    # Simple keyword extraction
    words = re.findall(r'\b[a-zA-Z]{' + str(min_length) + ',}\b', text.lower())
    
    # Remove common stop words
    stop_words = {
        'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
        'by', 'from', 'this', 'that', 'these', 'those', 'is', 'are', 'was',
        'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
        'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can'
    }
    
    keywords = [word for word in words if word not in stop_words]
    
    # Remove duplicates while preserving order
    seen = set()
    result = []
    for word in keywords:
        if word not in seen:
            seen.add(word)
            result.append(word)
    
    return result


def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Safely get value from dictionary with nested key support"""
    try:
        keys = key.split('.')
        value = data
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default
    except (KeyError, TypeError, AttributeError):
        return default


def validate_url(url: str) -> bool:
    """Basic URL validation"""
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return url_pattern.match(url) is not None


def parse_boolean(value: Any) -> bool:
    """Parse various formats to boolean"""
    if isinstance(value, bool):
        return value
    elif isinstance(value, str):
        return value.lower() in ('true', 't', 'yes', 'y', '1', 'on')
    elif isinstance(value, (int, float)):
        return bool(value)
    else:
        return False
