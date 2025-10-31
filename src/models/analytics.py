from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class QueryHistoryEntry(BaseModel):
    """
    Pydantic model for a single entry in the query history.
    """
    id: str = Field(alias='_id') # Map MongoDB's _id to id
    timestamp: datetime
    query_text: str
    paper_ids_filter: Optional[List[str]] = None
    top_k: int
    response_answer: str
    response_sources: List[str]
    response_confidence: float
    response_time_ms: int

    class Config:
        from_attributes = True
        populate_by_name = True # Allow alias '_id' to populate 'id'

class PopularTopic(BaseModel):
    """
    Pydantic model for a popular query topic.
    """
    query_text: str = Field(alias='_id') # The query text itself is the ID in aggregation
    count: int

    class Config:
        from_attributes = True
        populate_by_name = True # Allow alias '_id' to populate 'query_text'