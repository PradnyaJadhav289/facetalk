
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Welcome to FaceType API"
    assert data["status"] == "running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["application"] == "FaceType"
    assert data["status"] == "healthy"


def test_cors_allows_configured_frontend_origin():
    response = client.options(
        "/users/me",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "PATCH" in response.headers["access-control-allow-methods"]
    assert response.headers.get("access-control-allow-credentials") != "true"


def test_cors_does_not_allow_unconfigured_origin():
    response = client.options(
        "/users/me",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "PATCH",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
