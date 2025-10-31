import pytest
from fastapi.testclient import TestClient
from src.main import app  # Import our main FastAPI app

@pytest.fixture(scope="module")
def client():
    """
    Create a test client for the FastAPI app.
    This fixture will be used by all tests that need to make API calls.
    """
    with TestClient(app) as test_client:
        yield test_client