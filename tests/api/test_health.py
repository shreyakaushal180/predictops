from fastapi.testclient import TestClient

from predictops.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "predictops-api",
    }


def test_readiness_endpoint():
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_api_documentation_available():
    response = client.get("/openapi.json")

    assert response.status_code == 200