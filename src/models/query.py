from pydantic import BaseModel
from typing import List, Optional

class QueryRequest(BaseModel):
    """
    Pydantic model for an incoming query.
    """
    question: str
    top_k: int = 50
    paper_ids: Optional[List[str]] = None  # Optional list to filter by paper

class Citation(BaseModel):
    """
    Pydantic model for a single citation.
    """
    paper_title: str
    section: Optional[str]
    page: int
    relevance_score: float

class QueryResponse(BaseModel):
    """
    Pydantic model for the RAG response.
    """
    answer: str
    citations: List[Citation]
    sources_used: List[str]  # List of unique paper titles
    confidence: float