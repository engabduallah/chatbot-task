from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, AsyncGenerator, List
from pydantic import BaseModel


class LLMUsage(BaseModel):
    """Token usage information"""
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class LLMResponse(BaseModel):
    """Response from LLM"""
    content: str
    usage: Optional[LLMUsage] = None
    model: Optional[str] = None
    finish_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class LLMStreamChunk(BaseModel):
    """Streaming chunk from LLM"""
    content: str
    finish_reason: Optional[str] = None
    usage: Optional[LLMUsage] = None


class LLMMessage(BaseModel):
    """Message for LLM conversation"""
    role: str  # "system", "user", "assistant"
    content: str


class LLMClient(ABC):
    """Abstract base class for LLM clients"""
    
    def __init__(
        self,
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        timeout: int = 30
    ):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
    
    @abstractmethod
    async def complete(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Generate completion for messages"""
        pass
    
    @abstractmethod
    async def complete_stream(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate streaming completion for messages"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM provider is available"""
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the model"""
        pass
        
    def format_prompt(self, system_prompt: Optional[str], user_prompt: str) -> List[LLMMessage]:
        """Format prompts into message format"""
        messages = []
        
        if system_prompt:
            messages.append(LLMMessage(role="system", content=system_prompt))
            
        messages.append(LLMMessage(role="user", content=user_prompt))
        
        return messages
