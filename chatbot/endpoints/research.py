from __future__ import annotations
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
import logging

from schemas.research import ResearchRequest, ResearchResponse, PaperSummaryRequest, PaperSummaryResponse
from schemas.common import BaseResponse
from services.research_service import ResearchService


logger = logging.getLogger(__name__)
router = APIRouter()


async def get_research_service() -> ResearchService:
    """Dependency to get research service instance."""
    return ResearchService()


@router.post("/search", response_model=ResearchResponse)
async def search_research(
    request: ResearchRequest,
    research_service: ResearchService = Depends(get_research_service)
) -> ResearchResponse:
    """
    Search for research papers and get AI-powered summaries.
    
    Args:
        request: Research request with query and filtering options
        
    Returns:
        Research papers with summaries and metadata
        
    Raises:
        HTTPException: If search fails or no results found
    """
    try:
        logger.info(f"Searching research for: {request.query}")
        result = await research_service.search_papers(
            query=request.query,
            limit=request.limit,
            year_filter=request.year_filter,
            fields_of_study=request.fields_of_study,
            venue_filter=request.venue_filter,
            include_summary=request.include_summary
        )
        
        return ResearchResponse(
            success=True,
            message=f"Found {len(result.papers)} research papers",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"Search validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error searching research for '{request.query}': {e}")
        raise HTTPException(status_code=500, detail="Failed to search research papers")


@router.post("/summarize", response_model=PaperSummaryResponse)
async def summarize_paper(
    request: PaperSummaryRequest,
    research_service: ResearchService = Depends(get_research_service)
) -> PaperSummaryResponse:
    """
    Generate an AI-powered summary of a research paper.
    
    Args:
        request: Paper summary request with paper ID or URL
        
    Returns:
        Detailed AI-generated summary of the paper
        
    Raises:
        HTTPException: If paper not found or summarization fails
    """
    try:
        logger.info(f"Summarizing paper: {request.paper_id or request.paper_url}")
        
        if request.paper_id:
            result = await research_service.get_paper_summary(
                paper_id=request.paper_id,
                summary_type=request.summary_type
            )
        elif request.paper_url:
            result = await research_service.summarize_paper_from_url(
                url=request.paper_url,
                summary_type=request.summary_type
            )
        else:
            raise ValueError("Either paper_id or paper_url must be provided")
        
        return PaperSummaryResponse(
            success=True,
            message="Paper summary generated successfully",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"Summary request validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error summarizing paper: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate paper summary")


@router.get("/search/{query}")
async def simple_search(
    query: str,
    limit: int = 10,
    year_filter: Optional[str] = None,
    include_summary: bool = True,
    research_service: ResearchService = Depends(get_research_service)
) -> ResearchResponse:
    """
    Simple GET endpoint for research paper search.
    
    Args:
        query: Search query
        limit: Maximum number of results
        year_filter: Year filter (e.g., "2020-2024", "2023")
        include_summary: Whether to include AI summaries
        
    Returns:
        Research papers with summaries and metadata
        
    Raises:
        HTTPException: If search fails
    """
    try:
        logger.info(f"Simple research search for: {query}")
        result = await research_service.search_papers(
            query=query,
            limit=limit,
            year_filter=year_filter,
            include_summary=include_summary
        )
        
        return ResearchResponse(
            success=True,
            message=f"Found {len(result.papers)} research papers",
            data=result
        )
        
    except Exception as e:
        logger.error(f"Error in simple search for '{query}': {e}")
        raise HTTPException(status_code=500, detail="Failed to search research papers")


@router.get("/paper/{paper_id}")
async def get_paper_details(
    paper_id: str,
    include_summary: bool = True,
    research_service: ResearchService = Depends(get_research_service)
) -> BaseResponse:
    """
    Get detailed information about a specific research paper.
    
    Args:
        paper_id: Semantic Scholar paper ID
        include_summary: Whether to include AI-generated summary
        
    Returns:
        Detailed paper information
        
    Raises:
        HTTPException: If paper not found
    """
    try:
        logger.info(f"Getting paper details for: {paper_id}")
        
        if include_summary:
            result = await research_service.get_paper_summary(paper_id=paper_id)
        else:
            result = await research_service.get_paper_metadata(paper_id=paper_id)
        
        return BaseResponse(
            success=True,
            message="Paper details retrieved successfully",
            data=result
        )
        
    except ValueError as e:
        logger.warning(f"Paper not found: {paper_id} - {e}")
        raise HTTPException(status_code=404, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error getting paper details for {paper_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve paper details")


@router.get("/health")
async def health_check() -> BaseResponse:
    """Health check endpoint for research service."""
    return BaseResponse(
        success=True,
        message="Research service is healthy",
        data={"service": "research", "status": "ok"}
    )
