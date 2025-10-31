import os
from dotenv import load_dotenv

# --- THIS IS THE FIX ---
# We will only load the .env file if we are NOT in a test session.
# pytest will be responsible for setting the env vars during testing.
if os.getenv("PYTEST_RUNNING") is None:
    print("--- Running in NORMAL mode, loading .env file ---") # For debugging
    load_dotenv()
else:
    print("--- Running in TEST mode, skipping .env file ---") # For debugging
# --- END OF FIX ---


class Config:
    """
    Configuration class to hold all environment variables.
    """
    # Database URLs
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
    
    # Embedding Model
    EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    
    # LLM Provider
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
    
    # Ollama Config
    OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "tinyllama")
    
    # DeepSeek Config
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
    DEEPSEEK_API_BASE = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")

# Create a single instance of the Config to be imported by other modules
config = Config()