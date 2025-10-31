from fastapi.testclient import TestClient

def test_health_check(client: TestClient):
    """
    Test the /api/health endpoint.
    It should return a 200 OK status and the correct JSON response.
    """
    response = client.get("/api/health")
    
    # Check that the status code is 200 (OK)
    assert response.status_code == 200
    
    # Check that the response body is correct
    assert response.json() == {"status": "ok", "message": "API is running!"}