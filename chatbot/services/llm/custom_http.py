import json
from typing import List, Dict, Any, AsyncGenerator, Optional
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import LLMProviderError
from .base import LLMClient, LLMResponse, LLMMessage, LLMStreamChunk, LLMUsage


class CustomHTTPLLMClient(LLMClient):
    """Client for custom HTTP LLM (tst.llmar.net)"""
    
    def __init__(
        self,
        api_url: str = None,
        api_key: str = None,
        model: str = None,
        **kwargs
    ):
        self.api_url = api_url or settings.CUSTOM_LLM_API_URL
        self.api_key = api_key or settings.CUSTOM_LLM_API_KEY
        model = model or settings.CUSTOM_LLM_MODEL_NAME
        
        if not self.api_url or not self.api_key:
            raise LLMProviderError(
                "Custom HTTP LLM requires API URL and API key",
                error_code="MISSING_CREDENTIALS"
            )
        
        super().__init__(model=model, **kwargs)
        
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    
    def _format_request(self, messages: List[LLMMessage], **kwargs) -> Dict[str, Any]:
        """Format request for custom HTTP LLM"""
        # Combine messages into a single prompt
        prompt_parts = []
        
        for message in messages:
            if message.role == "system":
                prompt_parts.append(f"System: {message.content}")
            elif message.role == "user":
                prompt_parts.append(f"User: {message.content}")
            elif message.role == "assistant":
                prompt_parts.append(f"Assistant: {message.content}")
        
        prompt = "\n\n".join(prompt_parts)
        
        request_data = {
            "model": self.model,
            "model_version": settings.CUSTOM_LLM_MODEL_VERSION,
            "prompt": prompt,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens or 1000),
            "stream": kwargs.get("stream", False)
        }
        
        return request_data
    
    def _parse_response(self, response_data: Dict[str, Any]) -> LLMResponse:
        """Parse response from custom HTTP LLM"""
        try:
            content = response_data.get("response", "")
            
            # Extract usage information if available
            usage = None
            if "usage" in response_data:
                usage_data = response_data["usage"]
                usage = LLMUsage(
                    prompt_tokens=usage_data.get("prompt_tokens"),
                    completion_tokens=usage_data.get("completion_tokens"),
                    total_tokens=usage_data.get("total_tokens")
                )
            
            return LLMResponse(
                content=content,
                usage=usage,
                model=self.model,
                finish_reason=response_data.get("finish_reason", "stop"),
                metadata={"raw_response": response_data}
            )
            
        except Exception as e:
            raise LLMProviderError(
                f"Failed to parse LLM response: {str(e)}",
                error_code="PARSE_ERROR",
                details={"response": response_data}
            )
    
    async def complete(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Generate completion using custom HTTP LLM"""
        try:
            request_data = self._format_request(messages, **kwargs)
            
            async with HTTPClientWithRetry(timeout=self.timeout) as client:
                response = await client.post(
                    url=self.api_url,
                    headers=self._get_headers(),
                    json=request_data
                )
                
                if response.status_code != 200:
                    raise LLMProviderError(
                        f"LLM API returned status {response.status_code}: {response.text}",
                        error_code="API_ERROR",
                        details={"status_code": response.status_code, "response": response.text}
                    )
                
                response_data = response.json()
                return self._parse_response(response_data)
                
        except LLMProviderError:
            raise
        except Exception as e:
            logger.error(f"Custom HTTP LLM error: {str(e)}")
            raise LLMProviderError(
                f"Failed to complete request: {str(e)}",
                error_code="REQUEST_ERROR"
            )
    
    async def complete_stream(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate streaming completion"""
        try:
            request_data = self._format_request(messages, stream=True, **kwargs)
            
            async with HTTPClientWithRetry(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    self.api_url,
                    headers=self._get_headers(),
                    json=request_data
                ) as response:
                    
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise LLMProviderError(
                            f"LLM API returned status {response.status_code}: {error_text.decode()}",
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
                                    content = data.get("content", "")
                                    
                                    if content:
                                        yield LLMStreamChunk(
                                            content=content,
                                            finish_reason=data.get("finish_reason")
                                        )
                                        
                                except json.JSONDecodeError:
                                    continue  # Skip malformed JSON
                                    
        except LLMProviderError:
            raise
        except Exception as e:
            logger.error(f"Custom HTTP LLM streaming error: {str(e)}")
            raise LLMProviderError(
                f"Failed to stream completion: {str(e)}",
                error_code="STREAM_ERROR"
            )
    
    def is_available(self) -> bool:
        """Check if the custom HTTP LLM is available"""
        return bool(self.api_url and self.api_key)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            "provider": "custom_http",
            "model": self.model,
            "version": settings.CUSTOM_LLM_MODEL_VERSION,
            "api_url": self.api_url,
            "available": self.is_available()
        }
