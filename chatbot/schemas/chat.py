from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from .common import BaseResponse
from core.config import settings


class Source(BaseModel):
    """Source information for chat responses"""
    title: str
    url: Optional[str] = None
    type: str  # "wikipedia", "weather", "research", "product", "scraper"
    metadata: Optional[Dict[str, Any]] = None


class Message(BaseModel):
    """Chat message structure"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    """Request for chat interaction"""
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation context")
    user_id: Optional[str] = Field(None, description="User ID for personalization")
    provider_override: Optional[str] = Field(None, description="Override default LLM provider")
    include_sources: bool = Field(False, description="Include source references in response")
    stream: bool = Field(False, description="Stream response in real-time")
    use_llm_intent: bool = Field(default_factory=lambda: settings().USE_LLM_INTENT, description="Use LLM-based intent classification instead of regex")


class ChatResponse(BaseResponse):
    """Response for chat interaction"""
    reply: str = Field(..., description="AI assistant reply")
    intent: str = Field(..., description="Detected intent category")
    confidence: Optional[float] = Field(None, description="Intent detection confidence")
    sources: List[Source] = Field(default=[], description="Source references")
    usage: Optional[Dict[str, Any]] = Field(None, description="Token usage information")
    session_id: Optional[str] = Field(None, description="Session ID")
    meta: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class ChatHealthResponse(BaseResponse):
    """Health check response for chat service"""
    pass


class ProviderInfo(BaseModel):
    """LLM Provider information"""
    name: str
    display_name: str
    model: str
    available: bool = True
    status: Optional[str] = None


class ProvidersResponse(BaseModel):
    """Response for available providers"""
    current_provider: str
    available_providers: List[ProviderInfo]


class ConversationHistory(BaseModel):
    """Conversation history for context"""
    session_id: str
    messages: List[Message]
    created_at: str
    last_updated: str


class ConversationSummary(BaseModel):
    """Summary of conversation context"""
    session_id: str
    summary: str
    key_topics: List[str]
    message_count: int
