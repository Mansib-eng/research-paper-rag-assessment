from pydantic import BaseModel, Field
from typing import List, Optional
import uuid

class Chunk(BaseModel):
    """
    Pydantic model for a text chunk.
    This will be the payload in Qdrant.
    """
    chunk_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    paper_id: str
    paper_title: str
    section: Optional[str] = "unknown"
    page: int
    content: str

class PaperMetadata(BaseModel):
    """
    Pydantic model for paper metadata.
    This will be stored in MongoDB.
    """
    paper_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    authors: List[str] = []
    year: Optional[int] = None
    source_filename: str
    chunk_ids: List[str] = []

    class Config:
        # This allows the model to be created from MongoDB's _id
        from_attributes = True  # <-- RENAMED from orm_mode
        validate_by_name = True # <-- RENAMED from allow_population_by_field_name
        
        # Helper for MongoDB's BSON _id
        @classmethod
        def from_mongo(cls, data: dict):
            if not data:
                return data
            id = data.pop('_id', None)
            return cls(**data, paper_id=str(id) if id else None)