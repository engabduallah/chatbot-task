from typing import List, Optional, Dict, Any
from core.config import settings
from core.logger import logger
from core.http_clients import HTTPClientWithRetry
from core.errors import ExternalServiceError
from core.utils import truncate_text, extract_keywords, safe_get
from schemas.research import ResearchRequest, ResearchResponse, Paper, Author
from services.llm.provider_factory import get_llm_client
from services.llm.base import LLMMessage


class ResearchService:
    """Service for retrieving and summarizing research papers"""
    
    def __init__(self):
        self.semantic_scholar_base = "https://api.semanticscholar.org/graph/v1"
        self.api_key = settings.SEMANTIC_SCHOLAR_API_KEY
        
    async def search_papers(self, request: ResearchRequest) -> ResearchResponse:
        """Search for research papers and create summary"""
        try:
            # Get papers from Semantic Scholar
            papers = await self._search_semantic_scholar(
                query=request.query,
                max_papers=request.limit,
                include_abstracts=request.include_summary
            )
            
            # If no papers found, try alternative search
            if not papers:
                papers = await self._search_alternative_sources(request.query, request.limit)
            
            if not papers:
                return ResearchResponse(
                    query=request.query,
                    summary=f"No research papers found for '{request.query}'. Try refining your search terms.",
                    papers=[],
                    sources_count=0
                )
            
            # Generate summary using LLM
            summary = await self._generate_summary(request.query, papers)
            
            return ResearchResponse(
                query=request.query,
                summary=summary,
                papers=papers,
                sources_count=len(papers)
            )
            
        except Exception as e:
            logger.error(f"Research service error for query '{request.query}': {str(e)}")
            raise ExternalServiceError(
                f"Failed to search research papers: {str(e)}",
                error_code="RESEARCH_ERROR"
            )
    
    async def _search_semantic_scholar(
        self,
        query: str,
        max_papers: int = 5,
        include_abstracts: bool = True
    ) -> List[Paper]:
        """Search Semantic Scholar API"""
        try:
            url = f"{self.semantic_scholar_base}/paper/search"
            
            headers = {}
            if self.api_key:
                headers["x-api-key"] = self.api_key
            
            fields = ["title", "authors", "year", "citationCount", "venue", "paperId", "url"]
            if include_abstracts:
                fields.append("abstract")
            
            params = {
                "query": query,
                "limit": max_papers,
                "fields": ",".join(fields),
                "sort": "citationCount:desc"  # Sort by citation count
            }
            
            async with HTTPClientWithRetry(timeout=15) as client:
                response = await client.get(url, params=params, headers=headers)
                
                if response.status_code == 429:
                    logger.warning("Semantic Scholar rate limit exceeded")
                    return []
                elif response.status_code != 200:
                    logger.warning(f"Semantic Scholar API returned {response.status_code}")
                    return []
                
                data = response.json()
                papers_data = data.get("data", [])
                
                return [self._parse_semantic_scholar_paper(paper_data) for paper_data in papers_data]
                
        except Exception as e:
            logger.warning(f"Semantic Scholar search error: {str(e)}")
            return []
    
    def _parse_semantic_scholar_paper(self, data: Dict[str, Any]) -> Paper:
        """Parse paper data from Semantic Scholar"""
        authors = []
        for author_data in data.get("authors", []):
            authors.append(Author(
                name=safe_get(author_data, "name", "Unknown Author"),
                author_id=safe_get(author_data, "authorId")
            ))
        
        # Create paper URL
        paper_id = safe_get(data, "paperId")
        paper_url = safe_get(data, "url")
        if not paper_url and paper_id:
            paper_url = f"https://www.semanticscholar.org/paper/{paper_id}"
        
        abstract = safe_get(data, "abstract")
        if abstract:
            abstract = truncate_text(abstract, max_length=500)
        
        return Paper(
            title=safe_get(data, "title", "Unknown Title"),
            authors=authors,
            year=safe_get(data, "year"),
            abstract=abstract,
            url=paper_url,
            citation_count=safe_get(data, "citationCount", 0),
            venue=safe_get(data, "venue"),
            paper_id=paper_id
        )
    
    async def _search_alternative_sources(self, query: str, max_papers: int) -> List[Paper]:
        """Search alternative sources (scraper service, etc.)"""
        try:
            # Try the scraper service if available
            from services.scraping_service import search_query
            
            scraper_results = await search_query(query)
            
            papers = []
            results = scraper_results.get("results", [])[:max_papers]
            
            for i, result in enumerate(results):
                # Convert scraper result to Paper format
                title = safe_get(result, "title") or safe_get(result, "metadata", {}).get("title", f"Document {i+1}")
                
                paper = Paper(
                    title=title,
                    authors=[],  # Usually not available from scraper
                    year=None,
                    abstract=safe_get(result, "content", "")[:500] if result.get("content") else None,
                    url=safe_get(result, "url"),
                    citation_count=None,
                    venue="Web Search",
                    paper_id=f"scraper_{i}"
                )
                papers.append(paper)
            
            return papers
            
        except Exception as e:
            logger.debug(f"Alternative search failed: {str(e)}")
            return []
    
    async def _generate_summary(self, query: str, papers: List[Paper]) -> str:
        """Generate LLM-powered summary of research papers"""
        try:
            # Prepare content for summarization
            papers_content = []
            for i, paper in enumerate(papers, 1):
                content_parts = [f"{i}. **{paper.title}**"]
                
                if paper.authors:
                    authors_str = ", ".join([author.name for author in paper.authors[:3]])
                    if len(paper.authors) > 3:
                        authors_str += " et al."
                    content_parts.append(f"Authors: {authors_str}")
                
                if paper.year:
                    content_parts.append(f"Year: {paper.year}")
                
                if paper.venue:
                    content_parts.append(f"Venue: {paper.venue}")
                
                if paper.citation_count:
                    content_parts.append(f"Citations: {paper.citation_count}")
                
                if paper.abstract:
                    content_parts.append(f"Abstract: {paper.abstract}")
                
                papers_content.append("\n   ".join(content_parts))
            
            # Create summary prompt
            system_prompt = """You are a research assistant that creates concise summaries of academic papers. 
Your task is to analyze the provided papers and create a clear, informative summary that highlights:
1. Main themes and topics
2. Key findings or contributions
3. Research trends or patterns
4. Practical applications or implications

Keep the summary conversational but informative, around 5-7 sentences. Focus on what would be most useful to someone wanting to understand the current state of research in this area."""
            
            user_prompt = f"""Please summarize the following research papers related to "{query}":

{chr(10).join(papers_content)}

Provide a concise summary that captures the main themes, key findings, and implications of this research."""

            # Get LLM client and generate summary
            llm_client = get_llm_client()
            messages = [
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=user_prompt)
            ]
            
            response = await llm_client.complete(messages, temperature=0.3)
            
            return response.content.strip()
            
        except Exception as e:
            logger.warning(f"Failed to generate LLM summary: {str(e)}")
            
            # Fallback to simple summary
            return self._generate_simple_summary(query, papers)
    
    def _generate_simple_summary(self, query: str, papers: List[Paper]) -> str:
        """Generate a simple summary without LLM"""
        if not papers:
            return f"No research papers found for '{query}'."
        
        summary_parts = [
            f"Found {len(papers)} research papers related to '{query}'."
        ]
        
        # Add year range if available
        years = [p.year for p in papers if p.year]
        if years:
            year_range = f"{min(years)}-{max(years)}" if min(years) != max(years) else str(min(years))
            summary_parts.append(f"Research spans from {year_range}.")
        
        # Add top venues if available
        venues = [p.venue for p in papers if p.venue]
        if venues:
            unique_venues = list(set(venues))[:3]
            summary_parts.append(f"Key publication venues include: {', '.join(unique_venues)}.")
        
        # Add citation info
        citations = [p.citation_count for p in papers if p.citation_count]
        if citations:
            total_citations = sum(citations)
            summary_parts.append(f"Combined citations: {total_citations}.")
        
        summary_parts.append("See individual papers below for detailed abstracts and findings.")
        
        return " ".join(summary_parts)
    
    def is_available(self) -> bool:
        """Check if research service is available"""
        return True  # Always available, may fallback to scraper
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "provider": "semantic_scholar",
            "has_api_key": bool(self.api_key),
            "available": self.is_available()
        }


# Global service instance
_research_service: Optional[ResearchService] = None


def get_research_service() -> ResearchService:
    """Get or create the global research service"""
    global _research_service
    
    if _research_service is None:
        _research_service = ResearchService()
    
    return _research_service


async def search_research_papers(request: ResearchRequest) -> ResearchResponse:
    """Convenience function to search research papers"""
    service = get_research_service()
    return await service.search_papers(request)


# Legacy function for backward compatibility
async def summarize_research(query: str) -> str:
    """Legacy function that returns simple string summary"""
    try:
        request = ResearchRequest(query=query, limit=3)
        response = await search_research_papers(request)
        
        # Format as simple string for backward compatibility
        if response.papers:
            lines = [response.summary, "", "Top papers:"]
            for p in response.papers:
                year_str = f" ({p.year})" if p.year else ""
                cite_str = f", citations: {p.citation_count}" if p.citation_count else ""
                lines.append(f"- {p.title}{year_str}{cite_str}")
            return "\n".join(lines)
        else:
            return response.summary
            
    except Exception as e:
        logger.error(f"Legacy research function error: {str(e)}")
        return f"Error retrieving research: {str(e)}"
