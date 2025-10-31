from sentence_transformers import SentenceTransformer
from src.config import config
import logging

class EmbeddingService:
    """
    Service for generating text embeddings.
    """
    def __init__(self):
        try:
            # Load the model from config
            self.model = SentenceTransformer(config.EMBEDDING_MODEL_NAME)
            logging.info(f"Embedding model '{config.EMBEDDING_MODEL_NAME}' loaded.")
        except Exception as e:
            logging.error(f"Failed to load embedding model: {e}")
            raise

    def embed_text(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for a list of text strings.
        
        Args:
            texts (list[str]): A list of text chunks.
            
        Returns:
            list[list[float]]: A list of embedding vectors.
        """
        if not texts:
            return []
            
        try:
            logging.info(f"Generating embeddings for {len(texts)} chunks...")
            embeddings = self.model.encode(texts, convert_to_numpy=True).tolist()
            logging.info("Embeddings generated successfully.")
            return embeddings
        except Exception as e:
            logging.error(f"Failed to generate embeddings: {e}")
            return []

# Create a single instance to be used by the app
embedding_service = EmbeddingService()