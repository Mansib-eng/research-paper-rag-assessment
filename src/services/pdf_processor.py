import fitz  # PyMuPDF
import re
import logging
from src.models.paper import Chunk, PaperMetadata

class PDFProcessor:
    """
    Processes PDF files to extract metadata and text chunks.
    """
    
    def process(self, file_path: str, source_filename: str) -> tuple[PaperMetadata, list[Chunk]]:
        """
        Main processing function. Extracts metadata and creates text chunks.
        
        Args:
            file_path (str): The path to the PDF file.
            source_filename (str): The original name of the file.
            
        Returns:
            A tuple containing (PaperMetadata, list[Chunk]).
        """
        try:
            doc = fitz.open(file_path)
        except Exception as e:
            logging.error(f"Failed to open PDF {file_path}: {e}")
            return None, []

        logging.info(f"Processing {source_filename}...")
        
        # 1. Create PaperMetadata object
        metadata = self._extract_metadata(doc, source_filename)
        
        # 2. Extract and create chunks
        chunks = self._chunk_document(doc, metadata.paper_id, metadata.title)
        
        # 3. Add chunk IDs to metadata
        metadata.chunk_ids = [chunk.chunk_id for chunk in chunks]
        
        doc.close()
        
        logging.info(f"Finished processing. Found {len(chunks)} chunks.")
        return metadata, chunks

    def _extract_metadata(self, doc: fitz.Document, source_filename: str) -> PaperMetadata:
        """
        Extracts metadata (title, authors, year) from the PDF.
        """
        # Get metadata from PDF properties
        pdf_meta = doc.metadata
        title = pdf_meta.get('title', source_filename)
        authors_str = pdf_meta.get('author', '')
        
        # Clean up title
        if not title or title.lower() == 'untitled':
            title = source_filename.replace('.pdf', '').replace('_', ' ').capitalize()
        
        # Clean up authors
        authors = [a.strip() for a in authors_str.split(';') if a.strip()]

        # Try to find Year from text (PDF metadata is unreliable)
        year = None
        try:
            # Search first page text for a 4-digit number 19xx or 20xx
            first_page_text = doc[0].get_text()
            year_match = re.search(r'\b(19[89]\d|20[0-2]\d)\b', first_page_text)
            if year_match:
                year = int(year_match.group(0))
        except Exception:
            pass # Failed to find year, not critical

        return PaperMetadata(
            title=title,
            authors=authors,
            year=year,
            source_filename=source_filename
        )

    def _chunk_document(self, doc: fitz.Document, paper_id: str, paper_title: str) -> list[Chunk]:
        """
        Robust chunking based on paragraphs.
        """
        chunks = []
        current_section = "Introduction" # Start with a default
        
        # Regex to identify common section headers (we'll still try to use them)
        section_regex = re.compile(
            r'^\s*(ABSTRACT|INTRODUCTION|METHODS?|METHODOLOGY|RESULTS?|DISCUSSION|CONCLUSION|REFERENCES?|CORE METHODS|EMERGING TRENDS)\s*$',
            re.IGNORECASE
        )
        
        for page_num, page in enumerate(doc):
            # Get text as blocks, which preserves paragraph structure
            text_blocks = page.get_text("blocks")
            
            for block in text_blocks:
                block_text = block[4] # The 5th element is the text content
                
                # Clean up the text
                block_text = block_text.replace("-\n", "").replace("\n", " ").strip()
                if not block_text:
                    continue

                # Check if this block is a new section header
                section_match = section_regex.match(block_text)
                if section_match:
                    current_section = section_match.group(1).capitalize()
                    # Don't add headers as their own chunk, just update the section
                    continue 

                # If the block is not a header and has content, save it as a chunk
                if len(block_text) > 50: # Only save meaningful paragraphs
                    chunks.append(Chunk(
                        paper_id=paper_id,
                        paper_title=paper_title,
                        section=current_section,
                        page=page_num + 1,
                        content=block_text
                    ))
        
        return chunks

# Create a single instance
pdf_processor = PDFProcessor()