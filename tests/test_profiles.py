def create_user_and_login(client):

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Profile Tester",
            "email": "profile@example.com",
            "password": "TestPassword@123"
        }
    )

    assert response.status_code == 201

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def test_create_profile(client):

    headers = create_user_and_login(client)

    response = client.post(
        "/profiles/",
        headers=headers,
        json={
            "profile_name": "My Personal Profile",
            "control_settings": {
                "keyboard_layout": "qwerty",
                "sensitivity": 1.2,
                "dwell_time_ms": 1000
            }
        }
    )

    assert response.status_code == 201
    assert response.json()["profile_name"] == "My Personal Profile"


def test_get_profiles(client):

    headers = create_user_and_login(client)

    client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Default Profile"}
    )

    response = client.get(
        "/profiles/",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_activate_profile(client):

    headers = create_user_and_login(client)

    created = client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Main Profile"}
    )

    profile_id = created.json()["id"]

    response = client.post(
        f"/profiles/{profile_id}/activate",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is True


def test_update_profile(client):

    headers = create_user_and_login(client)

    created = client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Old Profile"}
    )

    profile_id = created.json()["id"]

    response = client.patch(
        f"/profiles/{profile_id}",
        headers=headers,
        json={"profile_name": "Updated Profile"}
    )

    assert response.status_code == 200
    assert response.json()["profile_name"] == "Updated Profile"


def test_unauthorized_profile_access(client):

    response = client.get("/profiles/")

    assert response.status_code == 401


def test_profile_not_found(client):

    headers = create_user_and_login(client)

    response = client.get(
        "/profiles/9999",
        headers=headers
    )

    assert response.status_code == 404