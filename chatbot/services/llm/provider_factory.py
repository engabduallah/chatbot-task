from typing import Dict, Type, Optional
from core.config import settings
from core.logger import logger
from core.errors import LLMProviderError
from .base import LLMClient
from .custom_http import CustomHTTPLLMClient
from .ollama import OllamaClient
from .openai import OpenAIClient
from .deepseek import DeepSeekClient


class LLMProviderFactory:
    """Factory for creating LLM provider clients"""
    
    # Registry of available providers
    PROVIDERS: Dict[str, Type[LLMClient]] = {
        "custom_http": CustomHTTPLLMClient,
        "ollama_local": OllamaClient,
        "ollama_remote": OllamaClient,
        "openai": OpenAIClient,
        "deepseek": DeepSeekClient
    }
    
    @classmethod
    def create_client(
        self,
        provider: Optional[str] = None,
        **kwargs
    ) -> LLMClient:
        """Create LLM client based on provider name"""
        
        provider = provider or settings.LLM_PROVIDER
        
        if provider not in self.PROVIDERS:
            available = ", ".join(self.PROVIDERS.keys())
            raise LLMProviderError(
                f"Unknown LLM provider: {provider}. Available: {available}",
                error_code="UNKNOWN_PROVIDER"
            )
        
        client_class = self.PROVIDERS[provider]
        
        try:
            # Handle provider-specific configurations
            if provider == "ollama_remote":
                # For remote Ollama, could use different base_url
                return client_class(**kwargs)
            elif provider == "ollama_local":
                # For local Ollama, ensure localhost URL
                kwargs.setdefault("base_url", "http://localhost:11434")
                return client_class(**kwargs)
            else:
                return client_class(**kwargs)
                
        except Exception as e:
            logger.error(f"Failed to create {provider} client: {str(e)}")
            raise LLMProviderError(
                f"Failed to initialize {provider} provider: {str(e)}",
                error_code="PROVIDER_INIT_ERROR"
            )
    
    @classmethod
    def get_available_providers(cls) -> Dict[str, Dict[str, any]]:
        """Get list of available providers with their status"""
        providers = {}
        
        for provider_name, client_class in cls.PROVIDERS.items():
            try:
                # Try to create client to check availability
                client = cls.create_client(provider_name)
                providers[provider_name] = {
                    "name": provider_name,
                    "display_name": provider_name.replace("_", " ").title(),
                    "available": client.is_available(),
                    "model_info": client.get_model_info()
                }
            except Exception as e:
                providers[provider_name] = {
                    "name": provider_name,
                    "display_name": provider_name.replace("_", " ").title(),
                    "available": False,
                    "error": str(e)
                }
        
        return providers
    
    @classmethod
    def get_current_provider(cls) -> Dict[str, any]:
        """Get information about the current provider"""
        try:
            client = cls.create_client()
            return {
                "provider": settings.LLM_PROVIDER,
                "available": client.is_available(),
                "model_info": client.get_model_info()
            }
        except Exception as e:
            return {
                "provider": settings.LLM_PROVIDER,
                "available": False,
                "error": str(e)
            }


# Convenience function for getting the default client
def get_llm_client(provider: Optional[str] = None, **kwargs) -> LLMClient:
    """Get LLM client instance"""
    return LLMProviderFactory.create_client(provider, **kwargs)
