import httpx
import asyncio
from typing import Optional, Dict, Any, Union
from core.config import settings
from core.logger import logger
import time
import random


class HTTPClientWithRetry:
    """HTTP client with retry logic and timeouts"""
    
    def __init__(
        self,
        timeout: int = None,
        max_retries: int = None,
        base_delay: float = 1.0,
        max_delay: float = 60.0
    ):
        self.timeout = timeout or settings.REQUEST_TIMEOUT_SECONDS
        self.max_retries = max_retries or settings.RETRY_MAX_ATTEMPTS
        self.base_delay = base_delay
        self.max_delay = max_delay
        
        # Create client with timeout configuration
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            follow_redirects=True
        )
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
        
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay with exponential backoff and jitter"""
        delay = min(self.base_delay * (2 ** attempt), self.max_delay)
        # Add jitter (±25%)
        jitter = delay * 0.25 * (random.random() * 2 - 1)
        return max(0, delay + jitter)
        
    def _should_retry(self, response: httpx.Response = None, exception: Exception = None) -> bool:
        """Determine if request should be retried"""
        if exception:
            # Retry on network errors, timeouts
            return isinstance(exception, (httpx.TimeoutException, httpx.NetworkError, httpx.ConnectError))
            
        if response:
            # Retry on 5xx errors and 429 (rate limit)
            return response.status_code >= 500 or response.status_code == 429
            
        return False
        
    async def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        data: Optional[Union[str, bytes]] = None,
        params: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with retry logic"""
        
        last_exception = None
        last_response = None
        
        for attempt in range(self.max_retries + 1):
            try:
                start_time = time.time()
                
                response = await self.client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=json,
                    data=data,
                    params=params,
                    **kwargs
                )
                
                duration = time.time() - start_time
                
                logger.info(
                    f"HTTP {method} {url} - {response.status_code} - {duration:.3f}s",
                    extra={
                        "method": method,
                        "url": url,
                        "status_code": response.status_code,
                        "duration": duration,
                        "attempt": attempt + 1
                    }
                )
                
                # Check if we should retry
                if not self._should_retry(response=response):
                    return response
                    
                last_response = response
                
            except Exception as e:
                duration = time.time() - start_time
                last_exception = e
                
                logger.warning(
                    f"HTTP {method} {url} failed - {str(e)} - {duration:.3f}s",
                    extra={
                        "method": method,
                        "url": url,
                        "error": str(e),
                        "duration": duration,
                        "attempt": attempt + 1
                    }
                )
                
                if not self._should_retry(exception=e):
                    raise e
                    
            # If this isn't the last attempt, wait before retrying
            if attempt < self.max_retries:
                delay = self._calculate_delay(attempt)
                logger.info(f"Retrying request in {delay:.2f}s (attempt {attempt + 2}/{self.max_retries + 1})")
                await asyncio.sleep(delay)
                
        # If we get here, all retries failed
        if last_exception:
            raise last_exception
        elif last_response:
            return last_response
        else:
            raise Exception("Request failed with no response or exception")
            
    async def get(self, url: str, **kwargs) -> httpx.Response:
        """Make GET request"""
        return await self.request("GET", url, **kwargs)
        
    async def post(self, url: str, **kwargs) -> httpx.Response:
        """Make POST request"""
        return await self.request("POST", url, **kwargs)
        
    async def put(self, url: str, **kwargs) -> httpx.Response:
        """Make PUT request"""
        return await self.request("PUT", url, **kwargs)
        
    async def delete(self, url: str, **kwargs) -> httpx.Response:
        """Make DELETE request"""
        return await self.request("DELETE", url, **kwargs)


# Utility functions for quick usage
async def get_with_retry(url: str, **kwargs) -> httpx.Response:
    """Quick GET request with retry"""
    async with HTTPClientWithRetry() as client:
        return await client.get(url, **kwargs)


async def post_with_retry(url: str, **kwargs) -> httpx.Response:
    """Quick POST request with retry"""
    async with HTTPClientWithRetry() as client:
        return await client.post(url, **kwargs)
