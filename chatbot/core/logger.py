import logging
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from contextvars import ContextVar
from core import config

# Context variable for request ID
request_id_context: ContextVar[Optional[str]] = ContextVar('request_id', default=None)


class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured JSON logging"""
    
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add request ID if available
        request_id = request_id_context.get()
        if request_id:
            log_entry["request_id"] = request_id
            
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
            
        # Add any extra fields
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)
            
        return json.dumps(log_entry)


def setup_logger(name: str = "chatbot") -> logging.Logger:
    """Set up structured logger"""
    logger = logging.getLogger(name)
    
    if not logger.handlers:  # Avoid duplicate handlers
        handler = logging.StreamHandler()
        
        if config.settings.APP_ENV == "development":
            # Use simple format for development
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
        else:
            # Use structured JSON format for production
            formatter = StructuredFormatter()
            
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        # Set log level
        log_level = getattr(logging, config.settings.LOG_LEVEL.upper(), logging.INFO)
        logger.setLevel(log_level)
        
        # Prevent propagation to root logger
        logger.propagate = False
    
    return logger


def set_request_id(request_id: Optional[str] = None) -> str:
    """Set request ID for current context"""
    if request_id is None:
        request_id = str(uuid.uuid4())
    request_id_context.set(request_id)
    return request_id


def get_request_id() -> Optional[str]:
    """Get current request ID"""
    return request_id_context.get()


def log_with_context(logger: logging.Logger, level: str, message: str, **kwargs):
    """Log with additional context fields"""
    extra_fields = kwargs
    if get_request_id():
        extra_fields["request_id"] = get_request_id()
    
    record = logger.makeRecord(
        logger.name, 
        getattr(logging, level.upper()), 
        "", 0, message, (), None
    )
    record.extra_fields = extra_fields
    logger.handle(record)


# Create main logger instance
logger = setup_logger()
