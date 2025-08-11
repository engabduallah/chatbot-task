from __future__ import annotations
from dataclasses import dataclass
from typing import Literal, List, Dict, Any
import re

# Simple ML-ish heuristic using regex + keywords. Can be replaced by LLM router or sklearn model.

Intent = Literal["greet", "city_info", "weather", "research", "product", "product_create", "fallback"]


@dataclass
class IntentResult:
    intent: Intent
    entities: dict
    confidence: float


CITY_WORDS = {"city", "capital", "population", "country", "tokyo", "paris", "london", "newyork", "sydney", "metropolitan", "downtown"}
WEATHER_WORDS = {"weather", "temperature", "forecast", "humidity", "climate", "rain", "sunny", "cloudy", "storm", "wind"}
RESEARCH_WORDS = {"paper", "study", "research", "citation", "author", "artificial", "intelligence", "science", "academic", "journal", "publication", "scholar", "thesis", "dissertation", "machine", "learning"}
PRODUCT_WORDS = {"product", "price", "sku", "stock", "catalog", "buy", "shop", "item", "electronics", "health", "home", "books", "sports"}
CATEGORY_WORDS = {"electronics", "health", "medical", "home", "books", "education", "sports", "fitness"}
PRODUCT_CREATE_WORDS = {"add", "create", "new", "register", "insert", "make"}


GREETING_RE = re.compile(r"\b(hi|hello|hey|good\s(morning|evening|afternoon))\b", re.I)

# Research patterns (CHECK FIRST - most specific for academic queries)
RESEARCH_RE = re.compile(r"(research|papers?|study|studies|find\s+papers?|search\s+papers?|academic)\s+(?:about|on|for)?\s*(?P<topic>[a-zA-Z\s\-]+)", re.I)
RESEARCH_SPECIFIC_RE = re.compile(r"(artificial\s+intelligence|machine\s+learning|deep\s+learning|neural\s+network|computer\s+science|data\s+science)", re.I)

# City patterns (specific city queries)
CITY_RE = re.compile(r"(tell me about|about|information about|info about)\s+(?:the\s+city\s+of\s+)?(?P<city>[a-zA-Z\s\-]+?)(?:\s+city)?(?:\?|$|\.)", re.I)
CITY_SPECIFIC_RE = re.compile(r"(?P<city>tokyo|paris|london|new\s*york|sydney|madrid|berlin|rome|moscow|beijing)\s+(?:city|capital|info|information)", re.I)

# Weather patterns
WEATHER_RE = re.compile(r"(weather|temperature|forecast|climate)\s+(?:like\s+)?(?:in|for|of)\s+(?P<city>[a-zA-Z\s]+?)(?:\?|$|\.)", re.I)

# Product patterns
PRODUCT_RE = re.compile(r"(?:show\s+me|find|search|get|look\s+for|give\s+me)\s+(?:all\s+)?(?P<name>[a-zA-Z0-9\s\-]+?)(?:\s+products?)?(?:\?|$|\.)", re.I)
PRODUCT_LIST_RE = re.compile(r"(?:all\s+)?(?P<name>[a-zA-Z0-9\s\-]+?)\s+products?(?:\?|$|\.)", re.I)
PRODUCT_SEARCH_RE = re.compile(r"products?\s+(?:like\s+|with\s+|containing\s+)?(?P<name>[a-zA-Z0-9\s\-]+?)(?:\?|$|\.)", re.I)
PRODUCT_CREATE_RE = re.compile(r"(add|create|new)\s+(?:product\s+)?(?P<details>.*)", re.I)


def classify_intent(text: str) -> IntentResult:
    t = text.strip()
    if not t:
        return IntentResult("fallback", {}, 0.0)

    if GREETING_RE.search(t):
        return IntentResult("greet", {}, 0.9)

    # Check research patterns FIRST (highest priority for academic queries)
    # Specific research terms get highest confidence
    if RESEARCH_SPECIFIC_RE.search(t):
        topic = RESEARCH_SPECIFIC_RE.search(t).group(0)
        return IntentResult("research", {"topic": topic}, 0.95)
    
    # General research patterns
    m = RESEARCH_RE.search(t)
    if m:
        topic = m.group("topic").strip() if m.group("topic") else ""
        return IntentResult("research", {"topic": topic}, 0.85)

    # Check weather patterns (specific format)
    m = WEATHER_RE.search(t)
    if m:
        city = m.group("city").strip() if m.group("city") else ""
        return IntentResult("weather", {"city": city}, 0.85)

    # Check specific city patterns
    m = CITY_SPECIFIC_RE.search(t)
    if m:
        city = m.group("city").strip() if m.group("city") else ""
        return IntentResult("city_info", {"city": city}, 0.9)

    # Check general city info patterns
    m = CITY_RE.search(t)
    if m:
        city = m.group("city").strip() if m.group("city") else ""
        # Don't classify as city if it contains research keywords
        if any(word in t.lower() for word in ["research", "study", "paper", "academic", "artificial", "intelligence", "machine", "learning"]):
            return IntentResult("research", {"topic": t}, 0.8)
        return IntentResult("city_info", {"city": city}, 0.8)

    # Check product creation patterns first (more specific)
    m = PRODUCT_CREATE_RE.search(t)
    if m:
        details = m.group("details").strip() if m.group("details") else ""
        return IntentResult("product_create", {"details": details}, 0.85)

    # Check product patterns with multiple regex patterns
    for pattern in [PRODUCT_RE, PRODUCT_LIST_RE, PRODUCT_SEARCH_RE]:
        m = pattern.search(t)
        if m:
            name = m.group("name").strip() if m.group("name") else ""
            return IntentResult("product", {"name": name}, 0.8)
    
    # Check for "show all" type patterns explicitly
    if re.search(r'\b(show\s+all|list\s+all|browse\s+all)\b', t, re.I):
        return IntentResult("product", {"name": "all"}, 0.8)

    # Keyword-based fallback classification
    lw = set(w.lower() for w in re.findall(r"\w+", t))
    if lw & WEATHER_WORDS:
        return IntentResult("weather", {}, 0.6)
    if lw & CITY_WORDS:
        return IntentResult("city_info", {}, 0.55)
    if lw & RESEARCH_WORDS:
        return IntentResult("research", {}, 0.65)
    if (lw & PRODUCT_CREATE_WORDS) and (lw & PRODUCT_WORDS):
        return IntentResult("product_create", {}, 0.7)
    # Check for single category words
    if lw & CATEGORY_WORDS:
        category = next(iter(lw & CATEGORY_WORDS))
        return IntentResult("product", {"name": category}, 0.75)
    if lw & PRODUCT_WORDS:
        return IntentResult("product", {}, 0.6)

    return IntentResult("research", {}, 0.4) if len(t.split()) > 6 else IntentResult("fallback", {}, 0.3)


def get_supported_intents() -> List[Dict[str, Any]]:
    """
    Get list of supported intents with descriptions and examples.
    
    Returns:
        List of intent information dictionaries
    """
    return [
        {
            "intent": "greet",
            "description": "Greeting and salutation messages",
            "examples": ["hello", "hi", "good morning", "hey there"],
            "confidence_threshold": 0.9
        },
        {
            "intent": "weather",
            "description": "Weather information queries",
            "examples": ["weather in London", "what's the temperature", "forecast for tomorrow"],
            "confidence_threshold": 0.6
        },
        {
            "intent": "city_info",
            "description": "City and location information",
            "examples": ["tell me about Paris", "population of Tokyo", "capital of France"],
            "confidence_threshold": 0.55
        },
        {
            "intent": "research",
            "description": "Academic research and paper searches",
            "examples": ["research about AI", "papers on machine learning", "studies about climate change"],
            "confidence_threshold": 0.4
        },
        {
            "intent": "product",
            "description": "Product information and catalog queries",
            "examples": ["product iPhone", "price of laptop", "stock for headphones"],
            "confidence_threshold": 0.6
        },
        {
            "intent": "product_create",
            "description": "Product creation and registration",
            "examples": ["add new product", "create item", "register product"],
            "confidence_threshold": 0.7
        },
        {
            "intent": "fallback",
            "description": "Default intent for unrecognized queries",
            "examples": ["unknown queries", "unclear requests"],
            "confidence_threshold": 0.0
        }
    ]
