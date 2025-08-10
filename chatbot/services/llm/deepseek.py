from typing import List, Dict, Any, AsyncGenerator, Optional
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import LLMProviderError
from .base import LLMClient, LLMResponse, LLMMessage, LLMStreamChunk, LLMUsage
import json


class DeepSeekClient(LLMClient):
    """Client for DeepSeek API"""
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        model: str = None,
        **kwargs
    ):
        self.api_key = api_key or settings.DEEPSEEK_API_KEY
        self.base_url = (base_url or settings.DEEPSEEK_BASE_URL).rstrip('/')
        model = model or settings.DEEPSEEK_MODEL
        
        if not self.api_key:
            raise LLMProviderError(
                "DeepSeek API key is required",
                error_code="MISSING_CREDENTIALS"
            )
        
        super().__init__(model=model, **kwargs)
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers for DeepSeek API"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    
    def _get_api_url(self) -> str:
        """Get the DeepSeek API URL"""
        return f"{self.base_url}/chat/completions"
    
    def _convert_messages(self, messages: List[LLMMessage]) -> List[Dict[str, str]]:
        """Convert internal message format to DeepSeek format"""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
    
    def _format_request(self, messages: List[LLMMessage], **kwargs) -> Dict[str, Any]:
        """Format request for DeepSeek API"""
        deepseek_messages = self._convert_messages(messages)
        
        request_data = {
            "model": self.model,
            "messages": deepseek_messages,
            "temperature": kwargs.get("temperature", self.temperature),
            "stream": kwargs.get("stream", False)
        }
        
        if self.max_tokens or kwargs.get("max_tokens"):
            request_data["max_tokens"] = kwargs.get("max_tokens", self.max_tokens)
        
        return request_data
    
    def _parse_usage(self, usage_data: Dict[str, Any]) -> Optional[LLMUsage]:
        """Parse DeepSeek usage information"""
        if not usage_data:
            return None
            
        return LLMUsage(
            prompt_tokens=usage_data.get("prompt_tokens"),
            completion_tokens=usage_data.get("completion_tokens"),
            total_tokens=usage_data.get("total_tokens")
        )
    
    def _parse_response(self, response_data: Dict[str, Any]) -> LLMResponse:
        """Parse response from DeepSeek API"""
        try:
            choices = response_data.get("choices", [])
            if not choices:
                raise LLMProviderError(
                    "No choices in DeepSeek response",
                    error_code="INVALID_RESPONSE"
                )
            
            choice = choices[0]
            message = choice.get("message", {})
            content = message.get("content", "")
            
            return LLMResponse(
                content=content,
                usage=self._parse_usage(response_data.get("usage")),
                model=response_data.get("model", self.model),
                finish_reason=choice.get("finish_reason", "stop"),
                metadata={"raw_response": response_data}
            )
            
        except Exception as e:
            raise LLMProviderError(
                f"Failed to parse DeepSeek response: {str(e)}",
                error_code="PARSE_ERROR",
                details={"response": response_data}
            )
    
    async def complete(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Generate completion using DeepSeek"""
        try:
            request_data = self._format_request(messages, **kwargs)
            
            async with HTTPClientWithRetry(timeout=self.timeout) as client:
                response = await client.post(
                    url=self._get_api_url(),
                    headers=self._get_headers(),
                    json=request_data
                )
                
                if response.status_code == 401:
                    raise LLMProviderError(
                        "Invalid DeepSeek API key",
                        error_code="INVALID_CREDENTIALS"
                    )
                elif response.status_code == 429:
                    raise LLMProviderError(
                        "DeepSeek rate limit exceeded",
                        error_code="RATE_LIMIT"
                    )
                elif response.status_code != 200:
                    raise LLMProviderError(
                        f"DeepSeek API returned status {response.status_code}: {response.text}",
                        error_code="API_ERROR",
                        details={"status_code": response.status_code, "response": response.text}
                    )
                
                response_data = response.json()
                return self._parse_response(response_data)
                
        except LLMProviderError:
            raise
        except Exception as e:
            logger.error(f"DeepSeek error: {str(e)}")
            raise LLMProviderError(
                f"Failed to complete request: {str(e)}",
                error_code="REQUEST_ERROR"
            )
    
    async def complete_stream(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate streaming completion using DeepSeek"""
        try:
            request_data = self._format_request(messages, stream=True, **kwargs)
            
            async with HTTPClientWithRetry(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    self._get_api_url(),
                    headers=self._get_headers(),
                    json=request_data
                ) as response:
                    
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise LLMProviderError(
                            f"DeepSeek API returned status {response.status_code}: {error_text.decode()}",
                            error_code="API_ERROR"
                        )
                    
                    buffer = ""
                    async for chunk in response.aiter_text():
                        buffer += chunk
                        
                        # Process complete lines
                        while "\n" in buffer:
                            line, buffer = buffer.split("\n", 1)
                            line = line.strip()
                            
                            if line.startswith("data: "):
                                data_str = line[6:]  # Remove "data: " prefix
                                
                                if data_str == "[DONE]":
                                    return
                                
                                try:
                                    data = json.loads(data_str)
                                    choices = data.get("choices", [])
                                    
                                    if choices:
                                        choice = choices[0]
                                        delta = choice.get("delta", {})
                                        content = delta.get("content", "")
                                        
                                        if content:
                                            yield LLMStreamChunk(
                                                content=content,
                                                finish_reason=choice.get("finish_reason")
                                            )
                                        
                                        # Send final chunk with usage if available
                                        if choice.get("finish_reason") and data.get("usage"):
                                            yield LLMStreamChunk(
                                                content="",
                                                finish_reason=choice.get("finish_reason"),
                                                usage=self._parse_usage(data.get("usage"))
                                            )
                                        
                                except json.JSONDecodeError:
                                    continue  # Skip malformed JSON
                                    
        except LLMProviderError:
            raise
        except Exception as e:
            logger.error(f"DeepSeek streaming error: {str(e)}")
            raise LLMProviderError(
                f"Failed to stream completion: {str(e)}",
                error_code="STREAM_ERROR"
            )
    
    def is_available(self) -> bool:
        """Check if DeepSeek is available"""
        return bool(self.api_key)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            "provider": "deepseek",
            "model": self.model,
            "base_url": self.base_url,
            "available": self.is_available()
        }
