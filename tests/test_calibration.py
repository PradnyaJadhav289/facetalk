def setup_profile(client):

    registration = client.post(
        "/auth/register",
        json={
            "full_name": "Calibration Tester",
            "email": "calibration@example.com",
            "password": "TestPassword@123"
        }
    )

    assert registration.status_code == 201

    token = registration.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    profile = client.post(
        "/profiles/",
        headers=headers,
        json={
            "profile_name": "Calibration Profile"
        }
    )

    profile_id = profile.json()["id"]

    client.post(
        f"/profiles/{profile_id}/activate",
        headers=headers
    )

    return headers, profile_id


def test_start_calibration(client):

    headers, profile_id = setup_profile(client)

    response = client.post(
        f"/calibration/profiles/{profile_id}/start",
        headers=headers
    )

    assert response.status_code == 201
    assert response.json()["status"] == "pending"


def test_complete_calibration(client):

    headers, profile_id = setup_profile(client)

    started = client.post(
        f"/calibration/profiles/{profile_id}/start",
        headers=headers
    )

    session_id = started.json()["id"]

    response = client.post(
        f"/calibration/{session_id}/complete",
        headers=headers,
        json={
            "baseline_data": {
                "eye_aspect_ratio": 0.25,
                "mouth_aspect_ratio": 0.18,
                "head_position": {
                    "x": 0.5,
                    "y": 0.5
                }
            },
            "quality_score": 92.5,
            "gestures": [
                {
                    "gesture_name": "blink_left",
                    "threshold_value": 0.19,
                    "sensitivity": 1.0
                },
                {
                    "gesture_name": "mouth_open",
                    "threshold_value": 0.35,
                    "sensitivity": 1.2
                },
                {
                    "gesture_name": "head_left",
                    "threshold_value": 0.22,
                    "sensitivity": 1.0
                }
            ]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["quality_score"] == 92.5
    assert len(data["gestures"]) == 3


def test_invalid_gesture(client):

    headers, profile_id = setup_profile(client)

    started = client.post(
        f"/calibration/profiles/{profile_id}/start",
        headers=headers
    )

    session_id = started.json()["id"]

    response = client.post(
        f"/calibration/{session_id}/complete",
        headers=headers,
        json={
            "baseline_data": {"eye_aspect_ratio": 0.25},
            "quality_score": 80,
            "gestures": [
                {
                    "gesture_name": "invalid_gesture",
                    "threshold_value": 0.2,
                    "sensitivity": 1
                }
            ]
        }
    )

    assert response.status_code == 422


def test_calibration_requires_active_profile(client):

    registration = client.post(
        "/auth/register",
        json={
            "full_name": "Inactive Tester",
            "email": "inactive@example.com",
            "password": "TestPassword@123"
        }
    )

    headers = {
        "Authorization": (
            f"Bearer {registration.json()['access_token']}"
        )
    }

    profile = client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Inactive Profile"}
    )

    profile_id = profile.json()["id"]

    response = client.post(
        f"/calibration/profiles/{profile_id}/start",
        headers=headers
    )

    assert response.status_code == 400