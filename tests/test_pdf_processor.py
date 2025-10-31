import os
from src.services.pdf_processor import pdf_processor
from src.models.paper import PaperMetadata, Chunk

# We'll test using one of our sample papers
SAMPLE_PAPER_PATH = "sample_papers/paper_1.pdf"
SAMPLE_PAPER_NAME = "paper_1.pdf"

def test_pdf_processor_metadata():
    """
    Tests the metadata extraction from the PDF processor.
    """
    assert os.path.exists(SAMPLE_PAPER_PATH), "Sample paper not found for testing"
    
    metadata, chunks = pdf_processor.process(SAMPLE_PAPER_PATH, SAMPLE_PAPER_NAME)
    
    # Test if metadata is extracted
    assert metadata is not None
    assert isinstance(metadata, PaperMetadata)
    assert metadata.title is not None
    assert metadata.source_filename == SAMPLE_PAPER_NAME
    
    # Test if chunks are created
    assert chunks is not None
    assert len(chunks) > 0
    assert isinstance(chunks[0], Chunk)
    
    # Test if chunk data is linked correctly
    assert chunks[0].paper_id == metadata.paper_id
    assert chunks[0].paper_title == metadata.title
    assert chunks[0].content is not None
    assert chunks[0].page > 0
    
    # Test if chunk IDs are linked in metadata
    assert len(metadata.chunk_ids) == len(chunks)
    assert metadata.chunk_ids[0] == chunks[0].chunk_id