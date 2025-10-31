from qdrant_client import QdrantClient, models
from src.config import config
import logging

class QdrantService:
    """
    Service for interacting with Qdrant vector database.
    """
    COLLECTION_NAME = "research_papers"
    
    def __init__(self):
        try:
            # Initialize the client.
            # Using QDRANT_URL from our config
            self.client = QdrantClient(url=config.QDRANT_URL)
            self.recreate_collection() # Ensure the collection is fresh on startup
            logging.info(f"Connected to Qdrant at {config.QDRANT_URL}")
        except Exception as e:
            logging.error(f"Failed to connect to Qdrant: {e}")
            raise

    def recreate_collection(self):
        """
        Create or recreate the collection for storing paper vectors.
        """
        try:
            self.client.recreate_collection(
                collection_name=self.COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    # The embedding model 'all-MiniLM-L6-v2' produces
                    # vectors of dimension 384.
                    size=384, 
                    distance=models.Distance.COSINE
                )
            )
            logging.info(f"Collection '{self.COLLECTION_NAME}' created successfully.")
        except Exception as e:
            logging.error(f"Failed to create collection: {e}")

    def upsert_chunks(self, chunks: list, vectors: list):
        """
        Upsert (insert or update) a batch of text chunks and their vectors
        into the Qdrant collection.
        
        Args:
            chunks (list): A list of dictionaries, each being a chunk payload.
            vectors (list): A list of embedding vectors corresponding to the chunks.
        """
        if not chunks or not vectors or len(chunks) != len(vectors):
            logging.warning("No chunks or vectors to upsert, or lengths mismatch.")
            return

        try:
            self.client.upsert(
                collection_name=self.COLLECTION_NAME,
                points=models.Batch(
                    # We need a unique ID for each point. We'll use the chunk_id.
                    ids=[chunk['chunk_id'] for chunk in chunks],
                    vectors=vectors,
                    payloads=chunks
                )
            )
            logging.info(f"Successfully upserted {len(chunks)} chunks.")
        except Exception as e:
            logging.error(f"Failed to upsert chunks: {e}")

# Create a single instance to be used by the app
qdrant_service = QdrantService()