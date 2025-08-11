from pydantic_settings import BaseSettings
from typing import Optional, List
from pathlib import Path


class Settings(BaseSettings):
    # App Configuration (following auth service pattern)
    APP_NAME: str = "chatbot"
    APP_TITLE: str = "Intelligent Multi-Domain Chatbot"
    APP_DESCRIPTION: str = "Multi-domain chatbot with weather, research, and product support"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    CORS_ALLOWED_ORIGINS: str = "*"
    
    # Server Configuration
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8001
    
    # Database Configuration
    DATABASE_URL: str = "postgresql://user:password@localhost/chatbot_db"
    DB_SCHEMA_NAME: str = "develop"
    
    # LLM Configuration
    LLM_PROVIDER: str = "custom_http"  # custom_http, ollama_local, ollama_remote, openai, deepseek
    USE_LLM_INTENT: bool = False  # Toggle between LLM-based and regex-based intent classification
    
    # Custom LLM (llmar.net)
    CUSTOM_LLM_API_URL: Optional[str] = None
    CUSTOM_LLM_API_KEY: Optional[str] = None
    CUSTOM_LLM_MODEL_NAME: str = "vllm_qwen_qwq"
    CUSTOM_LLM_MODEL_VERSION: str = "1"
    
    # Ollama Configuration
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1"
    OLLAMA_TIMEOUT_SECONDS: int = 60
    
    # OpenAI Configuration
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: Optional[str] = None
    
    # DeepSeek Configuration  
    DEEPSEEK_API_KEY: Optional[str] = None
    DEEPSEEK_MODEL: str = "deepseek-chat"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    
    # Embeddings Configuration
    EMBEDDING_MODEL_NAME: str = "bge-large-en-v1.5"
    
    # Vector Database (Upstash)
    UPSTASH_VECTOR_REST_URL: Optional[str] = None
    UPSTASH_VECTOR_REST_TOKEN: Optional[str] = None
    UPSTASH_VECTOR_REST_READONLY_TOKEN: Optional[str] = None
    VECTOR_INDEX_INTENTS: str = "intents"
    VECTOR_INDEX_RESEARCH: str = "research_corpus"
    VECTOR_INDEX_MEMORY: str = "chat_memory"
    
    # External APIs
    OPENWEATHER_API_KEY: Optional[str] = None
    SEMANTIC_SCHOLAR_API_KEY: Optional[str] = None
    WEBSITE_SCRAPER_BASE_URL: Optional[str] = None
    
    # Wikipedia Configuration
    WIKIPEDIA_LANGUAGE: str = "en"
    
    # UI Configuration
    STREAMLIT_API_BASE: str = "http://localhost:8001"
    
    # Misc Configuration
    REQUEST_TIMEOUT_SECONDS: int = 20
    RETRY_MAX_ATTEMPTS: int = 2
    CACHE_TTL_SECONDS: int = 300
    
    @property
    def origins_list(self) -> List[str]:
        """Convert comma-separated CORS_ALLOWED_ORIGINS string to list"""
        if self.CORS_ALLOWED_ORIGINS == "*":
            return ["*"]
        elif self.CORS_ALLOWED_ORIGINS == "NONE":
            return []
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]
    
    class Config:
        env_file = ".env"


# Create settings instance
settings = Settings()
