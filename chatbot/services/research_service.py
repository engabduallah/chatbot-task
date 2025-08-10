import asyncio
import logging
from typing import List, Optional, Dict, Any
import httpx
from core.config import settings
from schemas.research import ResearchRequest, ResearchResponse, Paper, Author
from core.logger import logger


class ResearchService:
    """Service for searching research papers using Semantic Scholar API"""
    
    def __init__(self):
        self.base_url = "https://api.semanticscholar.org/graph/v1"
        self.api_key = getattr(settings, 'SEMANTIC_SCHOLAR_API_KEY', None)
        
        # Handle case where API key is set to "None" string
        if self.api_key in [None, "None", "none", ""]:
            self.api_key = None
        
        self.headers = {}
        if self.api_key:
            self.headers["x-api-key"] = self.api_key
        
        # Timeout configuration
        self.timeout = httpx.Timeout(30.0, connect=10.0)
        
    async def search_papers(self, request: ResearchRequest) -> ResearchResponse:
        """Search for research papers using Semantic Scholar API"""
        try:
            logger.info(f"Searching papers for query: {request.query}")
            
            # Use the paper bulk search endpoint for better performance
            papers = await self._search_semantic_scholar_bulk(
                query=request.query,
                limit=request.limit,
                year_filter=request.year_filter,
                fields_of_study=request.fields_of_study,
                venue_filter=request.venue_filter
            )
            
            if not papers:
                return ResearchResponse(
                    query=request.query,
                    summary=f"No research papers found for '{request.query}'. Try refining your search terms.",
                    papers=[],
                    total_found=0,
                    sources_count=0
                )
            
            # Generate summary
            summary = await self._generate_research_summary(papers, request.query)
            
            return ResearchResponse(
                query=request.query,
                summary=summary,
                papers=papers,
                total_found=len(papers),
                sources_count=1  # Using Semantic Scholar as source
            )
            
        except Exception as e:
            logger.error(f"Error searching papers: {str(e)}")
            return ResearchResponse(
                query=request.query,
                summary=f"An error occurred while searching for research papers: {str(e)}",
                papers=[],
                total_found=0,
                sources_count=0
            )
    
    async def _search_semantic_scholar_bulk(
        self,
        query: str,
        limit: int = 10,
        year_filter: Optional[str] = None,
        fields_of_study: Optional[List[str]] = None,
        venue_filter: Optional[str] = None
    ) -> List[Paper]:
        """Search papers using Semantic Scholar bulk search API"""
        try:
            url = f"{self.base_url}/paper/search/bulk"
            
            # Prepare query parameters according to official API
            params = {
                "query": query,
                "fields": "title,authors,year,abstract,url,citationCount,venue,paperId,fieldsOfStudy"
            }
            
            # Add optional filters
            if year_filter:
                params["year"] = year_filter
            if venue_filter:
                params["venue"] = venue_filter
            if fields_of_study:
                params["fieldsOfStudy"] = ",".join(fields_of_study)
            
            papers = []
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                
                data = response.json()
                
                if "data" in data:
                    for paper_data in data["data"][:limit]:  # Limit results
                        paper = self._parse_paper_data(paper_data)
                        if paper:
                            papers.append(paper)
                
                # Handle pagination if needed and we haven't reached limit
                token = data.get("token")
                while token and len(papers) < limit:
                    params["token"] = token
                    response = await client.get(url, params=params, headers=self.headers)
                    response.raise_for_status()
                    
                    data = response.json()
                    if "data" in data:
                        for paper_data in data["data"]:
                            if len(papers) >= limit:
                                break
                            paper = self._parse_paper_data(paper_data)
                            if paper:
                                papers.append(paper)
                    
                    token = data.get("token")
                    if not token:
                        break
            
            logger.info(f"Found {len(papers)} papers for query: {query}")
            return papers
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                logger.warning("Semantic Scholar API requires authentication. Add SEMANTIC_SCHOLAR_API_KEY to .env file for full access.")
                return []
            else:
                logger.error(f"HTTP error in Semantic Scholar API: {e.response.status_code} - {e.response.text}")
                return []
        except Exception as e:
            logger.error(f"Error in Semantic Scholar bulk search: {str(e)}")
            return []
    
    def _parse_paper_data(self, paper_data: Dict[str, Any]) -> Optional[Paper]:
        """Parse paper data from Semantic Scholar API response"""
        try:
            # Parse authors
            authors = []
            if "authors" in paper_data and paper_data["authors"]:
                for author_data in paper_data["authors"]:
                    if isinstance(author_data, dict) and "name" in author_data:
                        author = Author(
                            name=author_data["name"],
                            author_id=author_data.get("authorId")
                        )
                        authors.append(author)
            
            # Extract fields of study
            fields_of_study = []
            if "fieldsOfStudy" in paper_data and paper_data["fieldsOfStudy"]:
                fields_of_study = [field for field in paper_data["fieldsOfStudy"] if isinstance(field, str)]
            
            # Create Paper object
            paper = Paper(
                title=paper_data.get("title", ""),
                authors=authors,
                year=paper_data.get("year"),
                abstract=paper_data.get("abstract"),
                summary=paper_data.get("abstract", "")[:300] + "..." if paper_data.get("abstract") else None,
                url=paper_data.get("url"),
                citation_count=paper_data.get("citationCount", 0),
                venue=paper_data.get("venue"),
                paper_id=paper_data.get("paperId"),
                fields_of_study=fields_of_study
            )
            
            return paper
            
        except Exception as e:
            logger.warning(f"Error parsing paper data: {str(e)}")
            return None
    
    async def _generate_research_summary(self, papers: List[Paper], query: str) -> str:
        """Generate a summary of research papers"""
        if not papers:
            return f"No research papers found for '{query}'."
        
        # Create summary
        summary_lines = [f"Found {len(papers)} research papers for '{query}':"]
        summary_lines.append("")
        
        # Add top papers (limit to 3 for brevity)
        for i, paper in enumerate(papers[:3], 1):
            year_str = f" ({paper.year})" if paper.year else ""
            citations = f", {paper.citation_count} citations" if paper.citation_count else ""
            venue_str = f" in {paper.venue}" if paper.venue else ""
            
            summary_lines.append(f"{i}. {paper.title}{year_str}{citations}{venue_str}")
            
            if paper.summary:
                summary_lines.append(f"   {paper.summary[:150]}...")
            summary_lines.append("")
        
        # Add research trends
        if len(papers) > 1:
            years = [p.year for p in papers if p.year]
            if years:
                min_year, max_year = min(years), max(years)
                summary_lines.append(f"Research spans from {min_year} to {max_year}.")
            
            # Most common fields of study
            all_fields = [field for paper in papers for field in paper.fields_of_study]
            if all_fields:
                from collections import Counter
                common_fields = Counter(all_fields).most_common(3)
                field_names = [field for field, _ in common_fields]
                summary_lines.append(f"Common research areas: {', '.join(field_names)}")
        
        return "\n".join(summary_lines)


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
