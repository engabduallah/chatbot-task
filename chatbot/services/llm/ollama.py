import json
from typing import List, Dict, Any, AsyncGenerator
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import LLMProviderError
from .base import LLMClient, LLMResponse, LLMMessage, LLMStreamChunk, LLMUsage


class OllamaClient(LLMClient):
    """Client for Ollama (local or remote)"""
    
    def __init__(
        self,
        base_url: str = None,
        model: str = None,
        **kwargs
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip('/')
        model = model or settings.OLLAMA_MODEL
        
        super().__init__(model=model, **kwargs)
        
        # Override timeout with Ollama-specific setting
        self.timeout = settings.OLLAMA_TIMEOUT_SECONDS
        
    def _get_api_url(self) -> str:
        """Get the Ollama API URL"""
        return f"{self.base_url}/api/generate"
    
    def _format_messages_to_prompt(self, messages: List[LLMMessage]) -> str:
        """Convert messages to a single prompt for Ollama"""
        prompt_parts = []
        
        for message in messages:
            if message.role == "system":
                prompt_parts.append(f"System: {message.content}")
            elif message.role == "user":
                prompt_parts.append(f"Human: {message.content}")
            elif message.role == "assistant":
                prompt_parts.append(f"Assistant: {message.content}")
        
        # Add assistant prompt at the end
        prompt = "\n\n".join(prompt_parts) + "\n\nAssistant:"
        return prompt
    
    def _format_request(self, messages: List[LLMMessage], **kwargs) -> Dict[str, Any]:
        """Format request for Ollama"""
        prompt = self._format_messages_to_prompt(messages)
        
        request_data = {
            "model": self.model,
            "prompt": prompt,
            "stream": kwargs.get("stream", False),
            "options": {
                "temperature": kwargs.get("temperature", self.temperature),
                "num_predict": kwargs.get("max_tokens", self.max_tokens or 1000),
            }
        }
        
        return request_data
    
    def _parse_response(self, response_data: Dict[str, Any]) -> LLMResponse:
        """Parse response from Ollama"""
        try:
            content = response_data.get("response", "")
            
            # Extract usage information if available
            usage = None
            if "prompt_eval_count" in response_data or "eval_count" in response_data:
                usage = LLMUsage(
                    prompt_tokens=response_data.get("prompt_eval_count"),
                    completion_tokens=response_data.get("eval_count"),
                    total_tokens=(
                        response_data.get("prompt_eval_count", 0) + 
                        response_data.get("eval_count", 0)
                    ) if response_data.get("prompt_eval_count") and response_data.get("eval_count") else None
                )
            
            return LLMResponse(
                content=content,
                usage=usage,
                model=response_data.get("model", self.model),
                finish_reason="stop" if response_data.get("done", False) else "length",
                metadata={"raw_response": response_data}
            )
            
        except Exception as e:
            raise LLMProviderError(
                f"Failed to parse Ollama response: {str(e)}",
                error_code="PARSE_ERROR",
                details={"response": response_data}
            )
    
    async def complete(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Generate completion using Ollama"""
        try:
            request_data = self._format_request(messages, **kwargs)
            
            async with HTTPClientWithRetry(timeout=self.timeout) as client:
                response = await client.post(
                    url=self._get_api_url(),
                    json=request_data
                )
                
                if response.status_code != 200:
                    raise LLMProviderError(
                        f"Ollama API returned status {response.status_code}: {response.text}",
                        error_code="API_ERROR",
                        details={"status_code": response.status_code, "response": response.text}
                    )
                
                response_data = response.json()
                return self._parse_response(response_data)
                
        except LLMProviderError:
            raise
        except Exception as e:
            logger.error(f"Ollama error: {str(e)}")
            raise LLMProviderError(
                f"Failed to complete request: {str(e)}",
                error_code="REQUEST_ERROR"
            )
    
    async def complete_stream(
        self,
        messages: List[LLMMessage],
        **kwargs
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate streaming completion using Ollama"""
        try:
            request_data = self._format_request(messages, stream=True, **kwargs)
            
            async with HTTPClientWithRetry(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    self._get_api_url(),
                    json=request_data
                ) as response:
                    
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise LLMProviderError(
                            f"Ollama API returned status {response.status_code}: {error_text.decode()}",
                            error_code="API_ERROR"
                        )
                    
                    async for line in response.aiter_lines():
                        if line.strip():
                            try:
                                data = json.loads(line)
                                content = data.get("response", "")
                                
                                if content:
                                    yield LLMStreamChunk(
                                        content=content,
                                        finish_reason="stop" if data.get("done", False) else None
                                    )
                                
                                # If done, include final usage
                                if data.get("done", False):
                                    usage = LLMUsage(
                                        prompt_tokens=data.get("prompt_eval_count"),
                                        completion_tokens=data.get("eval_count"),
                                        total_tokens=(
                                            data.get("prompt_eval_count", 0) + 
                                            data.get("eval_count", 0)
                                        ) if data.get("prompt_eval_count") and data.get("eval_count") else None
                                    )
                                    yield LLMStreamChunk(
                                        content="",
                                        finish_reason="stop",
                                        usage=usage
                                    )
                                    return
                                        
                            except json.JSONDecodeError:
                                continue  # Skip malformed JSON
                                    
        except LLMProviderError:
            raise
        except Exception as e:
            logger.error(f"Ollama streaming error: {str(e)}")
            raise LLMProviderError(
                f"Failed to stream completion: {str(e)}",
                error_code="STREAM_ERROR"
            )
    
    async def is_available_async(self) -> bool:
        """Check if Ollama is available (async version)"""
        try:
            async with HTTPClientWithRetry(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/version")
                return response.status_code == 200
        except Exception:
            return False
    
    def is_available(self) -> bool:
        """Check if Ollama is available"""
        import asyncio
        try:
            return asyncio.run(self.is_available_async())
        except Exception:
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            "provider": "ollama",
            "model": self.model,
            "base_url": self.base_url,
            "available": self.is_available()
        }
