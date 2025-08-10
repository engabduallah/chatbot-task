from __future__ import annotations
from typing import Tuple, Dict, Any, Optional
from sqlalchemy.orm import Session
import logging

from core.intent import classify_intent, get_supported_intents
from core.config import settings
from services.weather_service import WeatherService
from services.city_service import CityService
from services.research_service import ResearchService
from services.product_service import describe_product, create_product_from_text
from services.llm.provider_factory import LLMProviderFactory


logger = logging.getLogger(__name__)


async def _llm_optional(prompt: str, provider_override: Optional[str] = None) -> str | None:
    """Try to call LLM service if available"""
    try:
        factory = LLMProviderFactory()
        provider = factory.create_client(provider_override)
        response = await provider.generate_response(prompt)
        return response.content
    except Exception as e:
        logger.warning(f"LLM call failed: {e}")
        return None


async def handle_message(
    message: str, 
    db: Session,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    preserve_context: bool = False,
    provider_override: Optional[str] = None
) -> tuple[str, str, Dict[str, Any] | None]:
    """
    Handle incoming chat message and route to appropriate service.
    
    Args:
        message: User message
        db: Database session
        session_id: Optional session ID for context
        user_id: Optional user ID for personalization
        preserve_context: Whether to preserve conversation context
        provider_override: Override default LLM provider
        
    Returns:
        Tuple of (reply, intent, metadata)
    """
    try:
        logger.info(f"Processing message: {message[:100]}... (session: {session_id})")
        
        # Classify intent
        ir = classify_intent(message)
        logger.info(f"Detected intent: {ir.intent} (confidence: {ir.confidence})")

        if ir.intent == "greet":
            return "Hello! How can I help you today?", ir.intent, {
                "confidence": ir.confidence,
                "session_id": session_id
            }

        if ir.intent == "weather":
            weather_service = WeatherService()
            city = ir.entities.get("city")
            
            # If no city extracted, try to extract from common patterns
            if not city:
                import re
                # Extract city name from common weather patterns
                patterns = [
                    r"weather\s+(?:like\s+)?(?:in|for|of)\s+([a-zA-Z\s]+?)(?:\?|$)",
                    r"(?:in|for)\s+([a-zA-Z\s]+?)(?:\?|$)",
                    r"([a-zA-Z\s]+)\s+weather",
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, message, re.I)
                    if match:
                        city = match.group(1).strip()
                        break
                
                if not city:
                    city = message.strip()
            
            try:
                info = await weather_service.get_current_weather(city)
                reply = f"Current weather in {info['city']}: {info['temperature']}°C, {info['description']}, humidity {info['humidity']}%."
                return reply, ir.intent, {
                    "weather_data": info,
                    "confidence": ir.confidence,
                    "session_id": session_id
                }
            except Exception as e:
                logger.error(f"Weather service error: {e}")
                return f"Sorry, I couldn't get weather information for {city}.", "error", None

        if ir.intent == "city_info":
            city_service = CityService()
            # Extract city name from entities or parse from message
            city = ir.entities.get("city")
            if not city:
                # Try to extract city name from common patterns
                import re
                city_match = re.search(r'(about|of)\s+([a-zA-Z\s]+)', message, re.I)
                if city_match:
                    city = city_match.group(2).strip()
                else:
                    # Remove common words and use what's left
                    words_to_remove = ['tell', 'me', 'about', 'information', 'info', 'city', 'of']
                    words = message.lower().split()
                    filtered_words = [w for w in words if w not in words_to_remove]
                    city = ' '.join(filtered_words) if filtered_words else message.strip()
            
            try:
                info = await city_service.get_city_info(city)
                # The service now returns a proper CityInfoResponse object
                city_name = info.city
                summary = info.summary
                
                reply = f"{city_name}: {summary[:200]}..." if summary and len(summary) > 200 else summary
                
                return reply, ir.intent, {
                    "city_data": info.model_dump() if hasattr(info, 'model_dump') else str(info),
                    "confidence": ir.confidence,
                    "session_id": session_id
                }
            except Exception as e:
                logger.error(f"City service error: {e}")
                return f"Sorry, I couldn't find information about {city}.", "error", None

        if ir.intent == "research":
            research_service = ResearchService()
            
            try:
                from schemas.research import ResearchRequest
                
                request = ResearchRequest(
                    query=message,
                    limit=3,
                    include_summary=True
                )
                
                result = await research_service.search_papers(request)
                
                if result.papers:
                    summary = f"Found {len(result.papers)} research papers:\n"
                    for paper in result.papers[:2]:  # Show top 2
                        summary += f"• {paper.title}: {paper.summary[:100] if paper.summary else 'No summary'}...\n"
                    
                    # Try LLM to condense further if configured
                    llm_summary = await _llm_optional(
                        f"Summarize these research findings concisely: {summary}",
                        provider_override
                    )
                    
                    return (llm_summary or summary), ir.intent, {
                        "research_data": result.model_dump() if hasattr(result, 'model_dump') else str(result),
                        "confidence": ir.confidence,
                        "session_id": session_id
                    }
                else:
                    return f"No research papers found for: {message}", "research", None
                    
            except Exception as e:
                logger.error(f"Research service error: {e}")
                return f"Sorry, I couldn't search research papers for: {message}", "error", None

        if ir.intent == "product":
            # Extract product search query more intelligently
            name = ir.entities.get("name")
            
            # If no name extracted, try to extract from common patterns
            if not name:
                import re
                # More comprehensive patterns for product search
                patterns = [
                    r"(?:show\s+me|find|search\s+for?|get|look\s+for)\s+(?:all\s+)?([a-zA-Z0-9\s]+?)(?:\s+products?)?(?:\?|$)",
                    r"(?:all\s+)?([a-zA-Z0-9\s]+?)\s+products?(?:\?|$)",
                    r"products?\s+(?:with\s+|containing\s+|like\s+)?([a-zA-Z0-9\s]+?)(?:\?|$)",
                    r"([a-zA-Z0-9\s]+)\s+product(?:s)?(?:\?|$)",
                    r"(?:any\s+|some\s+)?([a-zA-Z0-9\s]+?)(?:\s+available)?(?:\?|$)"
                ]
                
                # Check for "show all" or "all products" patterns first
                if re.search(r'\b(show\s+all|all\s+products?|browse\s+all|everything)\b', message, re.I):
                    name = "all"
                else:
                    for pattern in patterns:
                        match = re.search(pattern, message, re.I)
                        if match:
                            candidate = match.group(1).strip()
                            # Filter out very short or stop words
                            if len(candidate) > 2 and candidate.lower() not in ['all', 'any', 'some', 'the', 'for', 'with']:
                                name = candidate
                                break
                
                # If still no match, use a more lenient approach
                if not name:
                    # Remove common words and use what's left
                    words_to_remove = ['show', 'me', 'find', 'search', 'for', 'get', 'look', 'product', 'products', 'all', 'any', 'some']
                    words = message.lower().split()
                    filtered_words = [w for w in words if w not in words_to_remove and len(w) > 2]
                    name = ' '.join(filtered_words) if filtered_words else "all"
            
            # If name is just "all" or empty, show all products
            if not name or name.lower() in ['all', 'everything', 'products', 'show all', 'show', 'browse']:
                from crud.product_repo import get_all_products
                products = get_all_products(db, limit=10)
                
                if not products:
                    return "No products found in the catalog.", ir.intent, {
                        "confidence": ir.confidence,
                        "session_id": session_id
                    }
                
                reply = f"Here are the available products ({len(products)} shown):\n\n"
                for i, prod in enumerate(products, 1):
                    reply += f"{i}. {prod.name} - ${float(prod.price):.2f} ({prod.category})\n"
                    if prod.description:
                        reply += f"   {prod.description[:80]}{'...' if len(prod.description) > 80 else ''}\n"
                    reply += "\n"
                
                meta = {
                    "total_products": len(products),
                    "confidence": ir.confidence,
                    "session_id": session_id,
                    "search_type": "all_products"
                }
                
                return reply, ir.intent, meta
            
            # Search for specific products
            reply, meta = describe_product(db, name)
            
            # Try to enhance with LLM for better conversational response
            if meta and ir.confidence and ir.confidence > 0.7:
                search_type = meta.get("search_type", "search")
                total_found = meta.get("total_found", 0)
                
                if search_type == "category" and total_found > 1:
                    llm_prompt = f"You found {total_found} products in the {meta.get('search_query', '')} category. Make the response more conversational and helpful. Here's the current response: {reply}"
                    enhanced_reply = await _llm_optional(llm_prompt, provider_override)
                    if enhanced_reply:
                        reply = enhanced_reply
                elif total_found > 1:
                    llm_prompt = f"You found {total_found} products matching '{meta.get('search_query', '')}'. Make this product search response more conversational and helpful: {reply}"
                    enhanced_reply = await _llm_optional(llm_prompt, provider_override)
                    if enhanced_reply:
                        reply = enhanced_reply
            
            if meta:
                meta.update({
                    "confidence": ir.confidence,
                    "session_id": session_id,
                    "search_query": name
                })
            
            return reply, ir.intent, meta

        if ir.intent == "product_create":
            details = ir.entities.get("details") or message.strip()
            reply, meta = create_product_from_text(db, details)
            
            if meta:
                meta.update({
                    "confidence": ir.confidence,
                    "session_id": session_id
                })
            
            return reply, ir.intent, meta

        # fallback: ask LLM if available
        llm_response = await _llm_optional(
            f"User message: '{message}'. This is a multi-domain chatbot that can help with weather, city information, research papers, and product searches. Please provide a helpful response or guide the user to ask about these topics.",
            provider_override
        )
        if llm_response:
            return llm_response, "llm", {
                "provider": provider_override or settings.LLM_PROVIDER,
                "session_id": session_id
            }
            
        return (
            "I can help you with several things! Try asking about:\n• Weather: 'weather in London' or 'what's the weather like?'\n• Cities: 'tell me about Tokyo' or 'information about Paris'\n• Research: 'find papers about AI' or 'research on machine learning'\n• Products: 'find iPhone products', 'show electronics', or 'show all products'\n• Add products: 'add product Smart Watch $299' or 'create new item'\n\nWhat would you like to know?",
            "fallback",
            {"session_id": session_id}
        )
        
    except Exception as e:
        logger.error(f"Error processing message '{message}': {e}")
        return (
            f"An error occurred while processing your request: {str(e)}", 
            "error", 
            {"error": str(e), "session_id": session_id}
        )


async def get_orchestrator_health() -> Dict[str, Any]:
    """
    Check health of orchestrator and its components.
    
    Returns:
        Dictionary with health status of components
    """
    health_data = {
        "service": "orchestrator",
        "status": "healthy",
        "components": {}
    }
    
    try:
        # Check intent classification
        try:
            test_intent = classify_intent("hello")
            health_data["components"]["intent_classifier"] = {
                "status": "healthy",
                "test_result": test_intent.intent
            }
        except Exception as e:
            health_data["components"]["intent_classifier"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Check LLM providers
        try:
            factory = LLMProviderFactory()
            available_providers = factory.get_available_providers()
            health_data["components"]["llm_providers"] = {
                "status": "healthy" if available_providers else "no_providers",
                "available": available_providers
            }
        except Exception as e:
            health_data["components"]["llm_providers"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Check services
        services_status = {}
        
        try:
            weather_service = WeatherService()
            services_status["weather"] = "healthy"
        except Exception as e:
            services_status["weather"] = f"error: {e}"
            
        try:
            city_service = CityService()
            services_status["city"] = "healthy"
        except Exception as e:
            services_status["city"] = f"error: {e}"
            
        try:
            research_service = ResearchService()
            services_status["research"] = "healthy"
        except Exception as e:
            services_status["research"] = f"error: {e}"
        
        health_data["components"]["services"] = services_status
        
        # Check supported intents
        health_data["supported_intents"] = get_supported_intents()
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        health_data["status"] = "unhealthy"
        health_data["error"] = str(e)
    
    return health_data
