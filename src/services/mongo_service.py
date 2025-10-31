from pymongo import MongoClient
from src.config import config
import logging

class MongoService:
    """
    Service for interacting with MongoDB.
    """
    DATABASE_NAME = "research_assistant"
    PAPER_COLLECTION = "papers"
    HISTORY_COLLECTION = "query_history"
    
    def __init__(self):
        try:
            # Initialize the client using MONGO_URI from our config
            self.client = MongoClient(config.MONGO_URI)
            self.db = self.client[self.DATABASE_NAME]
            self.papers = self.db[self.PAPER_COLLECTION]
            self.query_history = self.db[self.HISTORY_COLLECTION]
            
            # Test connection
            self.client.server_info()
            logging.info(f"Connected to MongoDB at {config.MONGO_URI}")
        except Exception as e:
            logging.error(f"Failed to connect to MongoDB: {e}")
            raise

    def get_paper_collection(self):
        return self.papers
    
    def get_history_collection(self):
        return self.query_history

# Create a single instance to be used by the app
mongo_service = MongoService()