from uuid import uuid4


def register(client, full_name, email):
    response = client.post(
        "/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "TestPassword@123",
        },
    )
    assert response.status_code == 201
    return response.json()


def auth_headers(access_token):
    return {"Authorization": f"Bearer {access_token}"}


def test_update_current_user_and_fetch_updated_profile(client):
    registered = register(
        client,
        "Before Update",
        f"before-{uuid4().hex}@example.com",
    )
    headers = auth_headers(registered["access_token"])
    new_email = f"after-{uuid4().hex}@example.com"

    response = client.patch(
        "/users/me",
        headers=headers,
        json={"full_name": "  Updated User  ", "email": new_email},
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated User"
    assert response.json()["email"] == new_email
    assert "password_hash" not in response.json()

    fetched = client.get("/users/me", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["full_name"] == "Updated User"
    assert fetched.json()["email"] == new_email


def test_update_current_user_rejects_duplicate_email(client):
    first_user = register(
        client,
        "First User",
        f"first-{uuid4().hex}@example.com",
    )
    second_user = register(
        client,
        "Second User",
        f"second-{uuid4().hex}@example.com",
    )

    response = client.patch(
        "/users/me",
        headers=auth_headers(first_user["access_token"]),
        json={"email": second_user["user"]["email"]},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"


def test_update_current_user_rejects_invalid_or_empty_payload(client):
    registered = register(
        client,
        "Input Tester",
        f"input-{uuid4().hex}@example.com",
    )
    headers = auth_headers(registered["access_token"])

    blank_name = client.patch(
        "/users/me",
        headers=headers,
        json={"full_name": "  "},
    )
    empty_update = client.patch("/users/me", headers=headers, json={})

    assert blank_name.status_code == 422
    assert empty_update.status_code == 400


def test_update_current_user_requires_authentication(client):
    response = client.patch(
        "/users/me",
        json={"full_name": "Updated Name"},
    )

    assert response.status_code == 401
