from pydantic import BaseModel, Field
from typing import Optional, List
from .common import BaseResponse


class Author(BaseModel):
    """Author information from research papers"""
    name: str
    author_id: Optional[str] = None


class Paper(BaseModel):
    """Research paper information"""
    title: str
    authors: List[Author] = []
    year: Optional[int] = None
    abstract: Optional[str] = None
    summary: Optional[str] = None
    url: Optional[str] = None
    citation_count: Optional[int] = None
    venue: Optional[str] = None
    paper_id: Optional[str] = None
    fields_of_study: List[str] = []


class ResearchRequest(BaseModel):
    """Request for research paper search"""
    query: str = Field(..., description="Research query or topic")
    limit: int = Field(10, ge=1, le=50, description="Maximum number of papers to return")
    year_filter: Optional[str] = Field(None, description="Year filter (e.g., '2020-2024', '2023')")
    fields_of_study: Optional[List[str]] = Field(None, description="Filter by fields of study")
    venue_filter: Optional[str] = Field(None, description="Filter by publication venue")
    include_summary: bool = Field(True, description="Include AI-generated summaries")


class PaperSummaryRequest(BaseModel):
    """Request for paper summarization"""
    paper_id: Optional[str] = Field(None, description="Semantic Scholar paper ID")
    paper_url: Optional[str] = Field(None, description="URL to paper PDF or abstract")
    summary_type: str = Field("comprehensive", description="Type of summary: brief, comprehensive, technical")


class ResearchData(BaseModel):
    """Research search results data"""
    query: str
    papers: List[Paper] = []
    total_found: int = 0
    sources_used: List[str] = []


class PaperSummary(BaseModel):
    """Paper summary data"""
    paper_id: Optional[str] = None
    title: str
    authors: List[Author] = []
    summary: str
    key_findings: List[str] = []
    methodology: Optional[str] = None
    limitations: Optional[str] = None
    url: Optional[str] = None


class ResearchResponse(BaseResponse):
    """Response with research summary and papers"""
    query: str = Field(..., description="The search query")
    papers: List[Paper] = Field(default_factory=list, description="Found research papers") 
    summary: str = Field(..., description="Summary of the research findings")
    total_found: int = Field(0, description="Total number of papers found")
    sources_count: int = Field(0, description="Number of sources used")


class PaperSummaryResponse(BaseResponse):
    """Response for paper summarization"""
    pass
