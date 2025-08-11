"""
Prompt Manager Module

Handles loading and managing system prompts for the chatbot.
Provides structured prompt templates for different intents and operations.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class PromptManager:
    """Manages system prompts and templates for the chatbot"""
    
    def __init__(self, prompts_file: str = "prompts/system_prompts.json"):
        """
        Initialize prompt manager.
        
        Args:
            prompts_file: Path to the prompts JSON file
        """
        self.prompts_file = Path(prompts_file)
        self._prompts: Dict[str, Any] = {}
        self._load_prompts()
    
    def _load_prompts(self) -> None:
        """Load prompts from JSON file"""
        try:
            if self.prompts_file.exists():
                with open(self.prompts_file, 'r', encoding='utf-8') as f:
                    self._prompts = json.load(f)
                logger.info(f"Loaded prompts from {self.prompts_file}")
            else:
                logger.warning(f"Prompts file not found: {self.prompts_file}")
                self._prompts = self._get_default_prompts()
        except Exception as e:
            logger.error(f"Error loading prompts: {e}")
            self._prompts = self._get_default_prompts()
    
    def _get_default_prompts(self) -> Dict[str, Any]:
        """
        Get minimal default prompts if JSON file loading fails.
        This ensures the system continues working even with file issues.
        """
        return {
            "intent_detection": {
                "system_prompt": "You are an AI assistant that classifies user queries into different domains.",
                "user_template": "Classify this message: '{message}'\n\nRespond with only the category name.",
                "examples": []
            },
            "greeting": {
                "responses": [
                    "Hello! How can I help you today?"
                ]
            },
            "fallback": {
                "responses": [
                    "I can help you with weather, cities, research, and products. What would you like to know?"
                ]
            }
        }
    
    def get_intent_detection_prompt(self, message: str) -> Dict[str, str]:
        """
        Get intent detection prompt for LLM classification.
        
        Args:
            message: User message to classify
            
        Returns:
            Dictionary with system_prompt and user_prompt
        """
        intent_config = self._prompts.get("intent_detection", {})
        
        system_prompt = intent_config.get("system_prompt", "")
        user_template = intent_config.get("user_template", "Classify this message: '{message}'")
        
        user_prompt = user_template.format(message=message)
        
        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
    
    def get_domain_prompt(self, intent: str, **kwargs) -> Dict[str, str]:
        """
        Get domain-specific prompt for an intent.
        
        Args:
            intent: The detected intent (weather, city, research, etc.)
            **kwargs: Variables to substitute in templates
            
        Returns:
            Dictionary with system_prompt and user_prompt
        """
        # Map intent names to prompt keys
        prompt_key_map = {
            "greet": "greeting",
            "weather": "weather_query",
            "city_info": "city_information", 
            "research": "research_query",
            "product": "product_query",
            "product_create": "product_create"
        }
        
        prompt_key = prompt_key_map.get(intent, "fallback")
        domain_config = self._prompts.get(prompt_key, {})
        
        # Handle special cases (greeting, fallback) that have responses instead of system/user prompts
        if prompt_key in ["greeting", "fallback"] and "responses" in domain_config:
            # For greeting/fallback, use a simple system prompt and choose first response
            system_prompt = f"You are a helpful AI assistant. Respond to user {intent} appropriately."
            user_prompt = kwargs.get("query", kwargs.get("message", ""))
            
            # Optionally include example responses for context
            responses = domain_config.get("responses", [])
            if responses:
                system_prompt += f" Here are some example responses: {responses[0]}"
        else:
            system_prompt = domain_config.get("system_prompt", "You are a helpful assistant.")
            user_template = domain_config.get("user_template", "{query}")
            
            # Substitute variables in user template
            try:
                user_prompt = user_template.format(**kwargs)
            except KeyError as e:
                logger.warning(f"Missing template variable {e} for intent {intent}")
                user_prompt = str(kwargs.get("query", kwargs.get("message", "")))
        
        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
    
    def get_fallback_response(self) -> str:
        """Get a random fallback response"""
        fallback_config = self._prompts.get("fallback", {})
        responses = fallback_config.get("responses", ["How can I help you?"])
        
        import random
        return random.choice(responses)
    
    def get_greeting_response(self) -> str:
        """Get a random greeting response"""
        greeting_config = self._prompts.get("greeting", {})
        responses = greeting_config.get("responses", ["Hello! How can I help you?"])
        
        import random
        return random.choice(responses)
    
    def get_fallback_message(self, intent: str) -> str:
        """
        Get fallback message for a specific intent.
        
        Args:
            intent: The intent that failed
            
        Returns:
            Fallback message string
        """
        prompt_key_map = {
            "weather": "weather_query",
            "city_info": "city_information",
            "research": "research_query", 
            "product": "product_query",
            "product_create": "product_create"
        }
        
        prompt_key = prompt_key_map.get(intent, "fallback")
        domain_config = self._prompts.get(prompt_key, {})
        
        return domain_config.get("fallback", self.get_fallback_response())
    
    def reload_prompts(self) -> bool:
        """
        Reload prompts from file.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self._load_prompts()
            return True
        except Exception as e:
            logger.error(f"Error reloading prompts: {e}")
            return False


# Global prompt manager instance
_prompt_manager: Optional[PromptManager] = None


def get_prompt_manager() -> PromptManager:
    """Get or create global prompt manager instance"""
    global _prompt_manager
    if _prompt_manager is None:
        _prompt_manager = PromptManager()
    return _prompt_manager
