from __future__ import annotations
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional
import logging

from core.database import get_db_session
from schemas.chat import ChatRequest, ChatResponse, ChatHealthResponse
from schemas.common import BaseResponse
from services.orchestrator import handle_message


logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/ask", response_model=ChatResponse)
async def ask(
    req: ChatRequest, 
    db: Session = Depends(get_db_session)
) -> ChatResponse:
    """
    Main chat endpoint for conversational AI interactions.
    
    Args:
        req: Chat request with message and optional session_id
        db: Database session
        
    Returns:
        Chat response with reply, detected intent, and metadata
        
    Raises:
        HTTPException: If processing fails
    """
    try:
        logger.info(f"Processing chat message: {req.message[:100]}...")
        
        reply, intent, meta = await handle_message(
            message=req.message,
            db=db,
            session_id=req.session_id,
            user_id=req.user_id,
            provider_override=req.provider_override,
            use_llm_intent=req.use_llm_intent
        )
        
        return ChatResponse(
            reply=reply,
            intent=intent,
            meta=meta,
            session_id=req.session_id
        )
        
    except ValueError as e:
        logger.warning(f"Chat validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error processing chat message: {e}")
        raise HTTPException(status_code=500, detail="Failed to process chat message")


@router.post("/conversation", response_model=ChatResponse)
async def continue_conversation(
    req: ChatRequest,
    db: Session = Depends(get_db_session)
) -> ChatResponse:
    """
    Continue an existing conversation with context preservation.
    
    Args:
        req: Chat request with message and session_id for context
        db: Database session
        
    Returns:
        Chat response with conversational context
        
    Raises:
        HTTPException: If processing fails
    """
    try:
        if not req.session_id:
            raise ValueError("session_id is required for conversation continuation")
            
        logger.info(f"Continuing conversation {req.session_id}: {req.message[:100]}...")
        
        reply, intent, meta = await handle_message(
            message=req.message,
            db=db,
            session_id=req.session_id,
            user_id=req.user_id,
            preserve_context=True
        )
        
        return ChatResponse(
            reply=reply,
            intent=intent,
            meta=meta,
            session_id=req.session_id
        )
        
    except ValueError as e:
        logger.warning(f"Conversation validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error continuing conversation: {e}")
        raise HTTPException(status_code=500, detail="Failed to continue conversation")


@router.get("/health", response_model=ChatHealthResponse)
async def health_check() -> ChatHealthResponse:
    """
    Health check endpoint for chat service with component status.
    
    Returns:
        Health status of chat service and its components
    """
    try:
        # Test basic orchestrator functionality
        from services.orchestrator import get_orchestrator_health
        health_data = await get_orchestrator_health()
        
        return ChatHealthResponse(
            success=True,
            message="Chat service is healthy",
            data=health_data
        )
        
    except Exception as e:
        logger.error(f"Chat health check failed: {e}")
        return ChatHealthResponse(
            success=False,
            message=f"Chat service health check failed: {str(e)}",
            data={"service": "chat", "status": "unhealthy", "error": str(e)}
        )


@router.get("/intents")
async def get_supported_intents() -> BaseResponse:
    """
    Get list of supported chat intents and their descriptions.
    
    Returns:
        List of supported intents with descriptions
    """
    try:
        from core.intent import get_supported_intents
        intents = get_supported_intents()
        
        return BaseResponse(
            success=True,
            message="Supported intents retrieved successfully",
            data={"intents": intents}
        )
        
    except Exception as e:
        logger.error(f"Error getting supported intents: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve supported intents")
