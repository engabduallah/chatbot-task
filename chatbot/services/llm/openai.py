from typing import List, Dict, Any, AsyncGenerator, Optional
from core.config import settings
from core.logger import logger
from core.errors import LLMProviderError
from .base import LLMClient, LLMResponse, LLMMessage, LLMStreamChunk, LLMUsage

try:
    import openai
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class OpenAIClient(LLMClient):
    """Client for OpenAI API"""
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        model: str = None,
        **kwargs
    ):
        if not OPENAI_AVAILABLE:
            raise LLMProviderError(
                "OpenAI library not installed. Install with: pip install openai",
                error_code="MISSING_DEPENDENCY"
            )
        
        api_key = api_key or settings.OPENAI_API_KEY
        if not api_key:
            raise LLMProviderError(
                "OpenAI API key is required",
                error_code="MISSING_CREDENTIALS"
            )
        
        model = model or settings.OPENAI_MODEL
        
        super().__init__(model=model, **kwargs)
        
        # Initialize OpenAI client
        client_kwargs = {"api_key": api_key}
        if base_url or settings.OPENAI_BASE_URL:
            client_kwargs["base_url"] = base_url or settings.OPENAI_BASE_URL
            
        self.client = AsyncOpenAI(**client_kwargs)
    
    def _convert_messages(self, messages: List[LLMMessage]) -> List[Dict[str, str]]:
        """Convert internal message format to OpenAI format"""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
    
    def _parse_usage(self, usage) -> Optional[LLMUsage]:
        """Parse OpenAI usage information"""
        if not usage:
            return None
            
        return LLMUsage(
            prompt_tokens=getattr(usage, 'prompt_tokens', None),
            completion_tokens=getattr(usage, 'completion_tokens', None),
            total_tokens=getattr(usage, 'total_tokens', None)
        )
    
    async def complete(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Generate completion using OpenAI"""
        try:
            openai_messages = self._convert_messages(messages)
            
            completion_kwargs = {
                "model": self.model,
                "messages": openai_messages,
                "temperature": kwargs.get("temperature", self.temperature),
            }
            
            if self.max_tokens or kwargs.get("max_tokens"):
                completion_kwargs["max_tokens"] = kwargs.get("max_tokens", self.max_tokens)
            
            response = await self.client.chat.completions.create(**completion_kwargs)
            
            choice = response.choices[0]
            content = choice.message.content or ""
            
            return LLMResponse(
                content=content,
                usage=self._parse_usage(response.usage),
                model=response.model,
                finish_reason=choice.finish_reason,
                metadata={"raw_response": response.model_dump()}
            )
            
        except Exception as e:
            logger.error(f"OpenAI error: {str(e)}")
            if "api_key" in str(e).lower():
                raise LLMProviderError(
                    "Invalid OpenAI API key",
                    error_code="INVALID_CREDENTIALS"
                )
            elif "quota" in str(e).lower() or "billing" in str(e).lower():
                raise LLMProviderError(
                    "OpenAI quota exceeded or billing issue",
                    error_code="QUOTA_EXCEEDED"
                )
            else:
                raise LLMProviderError(
                    f"OpenAI API error: {str(e)}",
                    error_code="API_ERROR"
                )
    
    async def complete_stream(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate streaming completion using OpenAI"""
        try:
            openai_messages = self._convert_messages(messages)
            
            completion_kwargs = {
                "model": self.model,
                "messages": openai_messages,
                "temperature": kwargs.get("temperature", self.temperature),
                "stream": True,
            }
            
            if self.max_tokens or kwargs.get("max_tokens"):
                completion_kwargs["max_tokens"] = kwargs.get("max_tokens", self.max_tokens)
            
            stream = await self.client.chat.completions.create(**completion_kwargs)
            
            async for chunk in stream:
                if chunk.choices:
                    choice = chunk.choices[0]
                    
                    if choice.delta.content:
                        yield LLMStreamChunk(
                            content=choice.delta.content,
                            finish_reason=choice.finish_reason
                        )
                    
                    # Send final chunk with usage if available
                    if choice.finish_reason and chunk.usage:
                        yield LLMStreamChunk(
                            content="",
                            finish_reason=choice.finish_reason,
                            usage=self._parse_usage(chunk.usage)
                        )
                        
        except Exception as e:
            logger.error(f"OpenAI streaming error: {str(e)}")
            raise LLMProviderError(
                f"OpenAI streaming error: {str(e)}",
                error_code="STREAM_ERROR"
            )
    
    def is_available(self) -> bool:
        """Check if OpenAI is available"""
        return OPENAI_AVAILABLE and bool(settings.OPENAI_API_KEY)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            "provider": "openai",
            "model": self.model,
            "base_url": settings.OPENAI_BASE_URL,
            "available": self.is_available()
        }
