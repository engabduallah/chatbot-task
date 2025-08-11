"""
Enhanced LLM-based Intent Classification Module

Replaces regex-based classification with LLM-based classification using structured prompts.
Provides more robust and contextual intent detection.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal, Dict, Any, Optional

from services.prompt_manager import get_prompt_manager
from services.llm.provider_factory import LLMProviderFactory

logger = logging.getLogger(__name__)

Intent = Literal["greet", "city_info", "weather", "research", "product", "product_create", "fallback"]


@dataclass
class IntentResult:
    """Result of intent classification"""
    intent: Intent
    entities: Dict[str, Any]
    confidence: float
    reasoning: Optional[str] = None


class LLMIntentClassifier:
    """LLM-based intent classifier using structured prompts"""
    
    def __init__(self):
        self.prompt_manager = get_prompt_manager()
        self.llm_factory = LLMProviderFactory()
    
    async def classify_intent(self, message: str, provider_override: Optional[str] = None) -> IntentResult:
        """
        Classify user intent using LLM.
        
        Args:
            message: User message to classify
            provider_override: Optional LLM provider override
            
        Returns:
            IntentResult with classified intent and confidence
        """
        try:
            # Get intent detection prompt
            prompts = self.prompt_manager.get_intent_detection_prompt(message)
            
            # Get LLM client
            client = self.llm_factory.create_client(provider_override)
            
            # Format messages
            messages = client.format_prompt(prompts["system_prompt"], prompts["user_prompt"])
            
            # Generate classification
            response = await client.complete(messages)
            
            # Parse response
            intent, confidence = self._parse_intent_response(response.content, message)
            
            # Extract entities based on intent
            entities = self._extract_entities(message, intent)
            
            return IntentResult(
                intent=intent,
                entities=entities,
                confidence=confidence,
                reasoning=f"LLM classified as '{intent}'"
            )
            
        except Exception as e:
            logger.warning(f"LLM intent classification failed: {e}")
            # Fallback to regex-based classification
            return self._fallback_classification(message)
    
    def _parse_intent_response(self, response: str, message: str) -> tuple[Intent, float]:
        """
        Parse LLM response to extract intent and confidence.
        
        Args:
            response: LLM response content
            message: Original user message
            
        Returns:
            Tuple of (intent, confidence)
        """
        response_lower = response.strip().lower()
        
        # Map response to intents
        intent_map = {
            "greet": ("greet", 0.9),
            "greeting": ("greet", 0.9),
            "city": ("city_info", 0.8),
            "city_info": ("city_info", 0.8),
            "weather": ("weather", 0.85),
            "research": ("research", 0.8),
            "product": ("product", 0.8),
            "product_create": ("product_create", 0.85),
            "fallback": ("fallback", 0.3)
        }
        
        # Find matching intent
        for key, (intent, confidence) in intent_map.items():
            if key in response_lower:
                return intent, confidence
        
        # If no clear match, use heuristics
        if any(word in response_lower for word in ["hello", "hi", "greeting"]):
            return "greet", 0.7
        elif any(word in response_lower for word in ["weather", "temperature", "forecast"]):
            return "weather", 0.6
        elif any(word in response_lower for word in ["city", "location", "place"]):
            return "city_info", 0.6
        elif any(word in response_lower for word in ["research", "paper", "study"]):
            return "research", 0.6
        elif any(word in response_lower for word in ["product", "item", "catalog"]):
            return "product", 0.6
        
        return "fallback", 0.3
    
    def _extract_entities(self, message: str, intent: Intent) -> Dict[str, Any]:
        """
        Extract entities from message based on intent.
        
        Args:
            message: User message
            intent: Classified intent
            
        Returns:
            Dictionary of extracted entities
        """
        entities = {}
        message_lower = message.lower()
        
        if intent == "weather":
            # Extract city for weather queries
            import re
            patterns = [
                r"weather\s+(?:in|for|of)\s+([a-zA-Z\s]+?)(?:\?|$|\.)",
                r"(?:in|for)\s+([a-zA-Z\s]+?)(?:\s+weather|\?|$)",
                r"([a-zA-Z\s]+?)\s+weather"
            ]
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    entities["city"] = match.group(1).strip()
                    break
        
        elif intent == "city_info":
            # Extract city for city info queries
            import re
            patterns = [
                r"(?:about|of)\s+([a-zA-Z\s]+?)(?:\?|$|\.)",
                r"tell\s+me\s+about\s+([a-zA-Z\s]+?)(?:\?|$)",
                r"information\s+about\s+([a-zA-Z\s]+?)(?:\?|$)"
            ]
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    entities["city"] = match.group(1).strip()
                    break
        
        elif intent == "research":
            # Extract topic for research queries
            import re
            patterns = [
                r"research\s+(?:about|on)\s+([a-zA-Z\s]+?)(?:\?|$|\.)",
                r"papers?\s+(?:about|on)\s+([a-zA-Z\s]+?)(?:\?|$)",
                r"(?:about|on)\s+([a-zA-Z\s]+?)(?:\s+research|\?|$)"
            ]
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    entities["topic"] = match.group(1).strip()
                    break
        
        elif intent == "product":
            # Extract product name for product queries
            import re
            patterns = [
                r"(?:find|search|show)\s+(?:me\s+)?([a-zA-Z0-9\s]+?)(?:\s+products?|\?|$)",
                r"([a-zA-Z0-9\s]+?)\s+products?(?:\?|$)",
                r"products?\s+(?:like\s+)?([a-zA-Z0-9\s]+?)(?:\?|$)"
            ]
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    name = match.group(1).strip()
                    if name not in ["all", "me", "any", "some"]:
                        entities["name"] = name
                        break
        
        elif intent == "product_create":
            # Extract details for product creation
            import re
            match = re.search(r"(?:add|create)\s+product\s+(.*)", message_lower)
            if match:
                entities["details"] = match.group(1).strip()
        
        return entities
    
    def _fallback_classification(self, message: str) -> IntentResult:
        """
        Fallback to simple regex-based classification.
        
        Args:
            message: User message
            
        Returns:
            IntentResult from regex classification
        """
        from core.intent import classify_intent as regex_classify
        
        # Use the original regex classifier as fallback
        result = regex_classify(message)
        
        return IntentResult(
            intent=result.intent,
            entities=result.entities,
            confidence=result.confidence * 0.8,  # Lower confidence for fallback
            reasoning="Fallback regex classification"
        )


# Global classifier instance
_intent_classifier: Optional[LLMIntentClassifier] = None


async def classify_intent_llm(message: str, provider_override: Optional[str] = None) -> IntentResult:
    """
    Classify intent using LLM-based classifier.
    
    Args:
        message: User message to classify
        provider_override: Optional LLM provider override
        
    Returns:
        IntentResult with classification
    """
    global _intent_classifier
    if _intent_classifier is None:
        _intent_classifier = LLMIntentClassifier()
    
    return await _intent_classifier.classify_intent(message, provider_override)
