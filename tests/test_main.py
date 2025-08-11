"""
Test main application endpoints.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint returns basic information."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()

    assert "message" in data
    assert "version" in data
    assert "timestamp" in data
    assert "status" in data
    assert data["status"] == "online"
    assert data["version"] == "0.1.0"


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()

    assert "status" in data
    assert "service" in data
    assert "timestamp" in data
    assert "version" in data
    assert "environment" in data
    assert "database" in data

    assert data["status"] == "healthy"
    assert data["service"] == "spectra"
    assert data["version"] == "0.1.0"


def test_api_status():
    """Test API status endpoint."""
    response = client.get("/api/v1/status")
    assert response.status_code == 200
    data = response.json()

    assert "api_version" in data
    assert "service" in data
    assert "status" in data
    assert "features" in data
    assert "timestamp" in data

    assert data["api_version"] == "v1"
    assert data["service"] == "spectra"
    assert data["status"] == "operational"

    # Verify features are marked as not implemented
    features = data["features"]
    assert features["assets"] == "not_implemented"
    assert features["transactions"] == "not_implemented"
    assert features["portfolio"] == "not_implemented"
    assert features["analysis"] == "not_implemented"


def test_app_title_and_version():
    """Test that app has correct title and version."""
    assert app.title == "Spectra API"
    assert app.version == "0.1.0"


def test_openapi_docs():
    """Test that OpenAPI docs are accessible."""
    response = client.get("/docs")
    assert response.status_code == 200

    response = client.get("/redoc")
    assert response.status_code == 200

    response = client.get("/openapi.json")
    assert response.status_code == 200
