
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import User, RefreshSession


TEST_DATABASE_URL = "sqlite://"


@pytest.fixture
def client():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register_user(client):
    return client.post(
        "/auth/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "TestPassword@123"
        }
    )


def test_user_registration(client):
    response = register_user(client)

    assert response.status_code == 201

    data = response.json()

    assert data["user"]["email"] == "test@example.com"
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]

    assert "password_hash" not in data["user"]


def test_duplicate_registration(client):
    register_user(client)

    response = register_user(client)

    assert response.status_code == 409


def test_user_login(client):
    register_user(client)

    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "TestPassword@123"
        }
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_invalid_password(client):
    register_user(client)

    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword@123"
        }
    )

    assert response.status_code == 401


def test_protected_profile(client):
    register_response = register_user(client)

    access_token = register_response.json()["access_token"]

    response = client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_refresh_token_rotation(client):
    register_response = register_user(client)

    old_refresh_token = register_response.json()["refresh_token"]

    response = client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh_token}
    )

    assert response.status_code == 200

    new_refresh_token = response.json()["refresh_token"]

    assert new_refresh_token != old_refresh_token

    # Old refresh token must not work again.
    old_token_response = client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh_token}
    )

    assert old_token_response.status_code == 401


def test_logout(client):
    register_response = register_user(client)

    refresh_token = register_response.json()["refresh_token"]

    response = client.post(
        "/auth/logout",
        json={"refresh_token": refresh_token}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Logged out successfully"

    # Revoked token cannot be refreshed.
    refresh_response = client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_token}
    )

    assert refresh_response.status_code == 401
