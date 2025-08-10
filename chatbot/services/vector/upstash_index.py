import json
from typing import List, Dict, Any, Optional, Tuple
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import VectorIndexError
from services.embeddings.bge_client import get_embedding_client


class UpstashVectorIndex:
    """Client for Upstash Vector database"""
    
    def __init__(
        self,
        rest_url: str = None,
        rest_token: str = None,
        readonly_token: str = None
    ):
        self.rest_url = (rest_url or settings.UPSTASH_VECTOR_REST_URL).rstrip('/')
        self.rest_token = rest_token or settings.UPSTASH_VECTOR_REST_TOKEN
        self.readonly_token = readonly_token or settings.UPSTASH_VECTOR_REST_READONLY_TOKEN
        
        if not self.rest_url or not self.rest_token:
            raise VectorIndexError(
                "Upstash Vector URL and token are required",
                error_code="MISSING_CREDENTIALS"
            )
        
        self.embedding_client = get_embedding_client()
    
    def _get_headers(self, readonly: bool = False) -> Dict[str, str]:
        """Get request headers for Upstash Vector API"""
        token = self.readonly_token if readonly and self.readonly_token else self.rest_token
        
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    
    async def upsert_vector(
        self,
        namespace: str,
        vector_id: str,
        vector: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Insert or update a single vector"""
        try:
            url = f"{self.rest_url}/upsert/{namespace}"
            
            data = {
                "id": vector_id,
                "vector": vector,
                "metadata": metadata or {}
            }
            
            async with HTTPClientWithRetry() as client:
                response = await client.post(
                    url=url,
                    headers=self._get_headers(),
                    json=data
                )
                
                if response.status_code not in [200, 201]:
                    raise VectorIndexError(
                        f"Upstash Vector upsert failed: {response.status_code} - {response.text}",
                        error_code="UPSERT_ERROR"
                    )
                
                return True
                
        except VectorIndexError:
            raise
        except Exception as e:
            logger.error(f"Vector upsert error: {str(e)}")
            raise VectorIndexError(
                f"Failed to upsert vector: {str(e)}",
                error_code="UPSERT_ERROR"
            )
    
    async def upsert_vectors(
        self,
        namespace: str,
        vectors: List[Dict[str, Any]]
    ) -> bool:
        """Insert or update multiple vectors"""
        try:
            url = f"{self.rest_url}/upsert/{namespace}"
            
            # Format vectors for batch upsert
            data = {
                "vectors": vectors
            }
            
            async with HTTPClientWithRetry() as client:
                response = await client.post(
                    url=url,
                    headers=self._get_headers(),
                    json=data
                )
                
                if response.status_code not in [200, 201]:
                    raise VectorIndexError(
                        f"Upstash Vector batch upsert failed: {response.status_code} - {response.text}",
                        error_code="BATCH_UPSERT_ERROR"
                    )
                
                return True
                
        except VectorIndexError:
            raise
        except Exception as e:
            logger.error(f"Vector batch upsert error: {str(e)}")
            raise VectorIndexError(
                f"Failed to batch upsert vectors: {str(e)}",
                error_code="BATCH_UPSERT_ERROR"
            )
    
    async def query_namespace(
        self,
        namespace: str,
        vector: List[float],
        top_k: int = 5,
        include_metadata: bool = True,
        include_values: bool = False,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Query vectors in a namespace"""
        try:
            url = f"{self.rest_url}/query/{namespace}"
            
            data = {
                "vector": vector,
                "topK": top_k,
                "includeMetadata": include_metadata,
                "includeValues": include_values
            }
            
            if filter_metadata:
                data["filter"] = filter_metadata
            
            async with HTTPClientWithRetry() as client:
                response = await client.post(
                    url=url,
                    headers=self._get_headers(readonly=True),
                    json=data
                )
                
                if response.status_code != 200:
                    if response.status_code == 404:
                        # Namespace doesn't exist or is empty
                        return []
                    else:
                        raise VectorIndexError(
                            f"Upstash Vector query failed: {response.status_code} - {response.text}",
                            error_code="QUERY_ERROR"
                        )
                
                result = response.json()
                return result.get("result", [])
                
        except VectorIndexError:
            raise
        except Exception as e:
            logger.error(f"Vector query error: {str(e)}")
            raise VectorIndexError(
                f"Failed to query vectors: {str(e)}",
                error_code="QUERY_ERROR"
            )
    
    async def query_by_text(
        self,
        namespace: str,
        text: str,
        top_k: int = 5,
        include_metadata: bool = True,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Query vectors by text (automatically generates embeddings)"""
        try:
            # Generate embeddings for the query text
            query_vector = self.embedding_client.embed_query(text)
            
            return await self.query_namespace(
                namespace=namespace,
                vector=query_vector,
                top_k=top_k,
                include_metadata=include_metadata,
                filter_metadata=filter_metadata
            )
            
        except Exception as e:
            logger.error(f"Text query error: {str(e)}")
            raise VectorIndexError(
                f"Failed to query by text: {str(e)}",
                error_code="TEXT_QUERY_ERROR"
            )
    
    async def upsert_exemplars(
        self,
        namespace: str,
        exemplars: List[Dict[str, Any]]
    ) -> bool:
        """Upsert intent exemplars with automatic embedding generation"""
        try:
            vectors = []
            
            for exemplar in exemplars:
                text = exemplar.get("text", "")
                if not text:
                    continue
                
                # Generate embeddings for the exemplar text
                vector = self.embedding_client.embed_document(text)
                
                vectors.append({
                    "id": exemplar.get("id", f"exemplar_{len(vectors)}"),
                    "vector": vector,
                    "metadata": {
                        "text": text,
                        "intent": exemplar.get("intent", ""),
                        **exemplar.get("metadata", {})
                    }
                })
            
            if vectors:
                return await self.upsert_vectors(namespace, vectors)
            else:
                logger.warning("No valid exemplars to upsert")
                return True
                
        except Exception as e:
            logger.error(f"Exemplar upsert error: {str(e)}")
            raise VectorIndexError(
                f"Failed to upsert exemplars: {str(e)}",
                error_code="EXEMPLAR_UPSERT_ERROR"
            )
    
    async def upsert_document_chunks(
        self,
        namespace: str,
        documents: List[Dict[str, Any]]
    ) -> bool:
        """Upsert document chunks with automatic embedding generation"""
        try:
            vectors = []
            
            for doc in documents:
                text = doc.get("text", "")
                if not text:
                    continue
                
                # Generate embeddings for the document text
                vector = self.embedding_client.embed_document(text)
                
                vectors.append({
                    "id": doc.get("id", f"doc_{len(vectors)}"),
                    "vector": vector,
                    "metadata": {
                        "text": text,
                        "source": doc.get("source", ""),
                        "title": doc.get("title", ""),
                        "url": doc.get("url", ""),
                        **doc.get("metadata", {})
                    }
                })
            
            if vectors:
                return await self.upsert_vectors(namespace, vectors)
            else:
                logger.warning("No valid documents to upsert")
                return True
                
        except Exception as e:
            logger.error(f"Document upsert error: {str(e)}")
            raise VectorIndexError(
                f"Failed to upsert documents: {str(e)}",
                error_code="DOCUMENT_UPSERT_ERROR"
            )
    
    async def delete_vector(self, namespace: str, vector_id: str) -> bool:
        """Delete a vector from the index"""
        try:
            url = f"{self.rest_url}/delete/{namespace}/{vector_id}"
            
            async with HTTPClientWithRetry() as client:
                response = await client.delete(
                    url=url,
                    headers=self._get_headers()
                )
                
                if response.status_code not in [200, 404]:
                    raise VectorIndexError(
                        f"Upstash Vector delete failed: {response.status_code} - {response.text}",
                        error_code="DELETE_ERROR"
                    )
                
                return True
                
        except VectorIndexError:
            raise
        except Exception as e:
            logger.error(f"Vector delete error: {str(e)}")
            raise VectorIndexError(
                f"Failed to delete vector: {str(e)}",
                error_code="DELETE_ERROR"
            )
    
    async def get_stats(self, namespace: str) -> Dict[str, Any]:
        """Get statistics for a namespace"""
        try:
            url = f"{self.rest_url}/info/{namespace}"
            
            async with HTTPClientWithRetry() as client:
                response = await client.get(
                    url=url,
                    headers=self._get_headers(readonly=True)
                )
                
                if response.status_code == 404:
                    return {"namespace": namespace, "vector_count": 0, "exists": False}
                elif response.status_code != 200:
                    raise VectorIndexError(
                        f"Upstash Vector stats failed: {response.status_code} - {response.text}",
                        error_code="STATS_ERROR"
                    )
                
                result = response.json()
                return {
                    "namespace": namespace,
                    "vector_count": result.get("vectorCount", 0),
                    "exists": True,
                    **result
                }
                
        except VectorIndexError:
            raise
        except Exception as e:
            logger.error(f"Vector stats error: {str(e)}")
            return {"namespace": namespace, "vector_count": 0, "exists": False, "error": str(e)}
    
    def is_available(self) -> bool:
        """Check if the vector index is available"""
        return bool(
            self.rest_url and 
            self.rest_token and 
            self.embedding_client.is_available()
        )
    
    def get_index_info(self) -> Dict[str, Any]:
        """Get information about the vector index"""
        return {
            "provider": "upstash_vector",
            "rest_url": self.rest_url,
            "embedding_model": self.embedding_client.get_model_info(),
            "available": self.is_available()
        }


# Global vector index instance
_vector_index: Optional[UpstashVectorIndex] = None


def get_vector_index() -> UpstashVectorIndex:
    """Get or create the global vector index"""
    global _vector_index
    
    if _vector_index is None:
        _vector_index = UpstashVectorIndex()
    
    return _vector_index
