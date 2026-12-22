
import pytest

from fastapi import HTTPException

from app.models import AccessibilityProfile
from app.ai.gesture_detector import GestureDetector
from app.services.gesture_calibration_service import load_gesture_detector


def create_active_profile(client, email="loader@example.com", activate=True):

    registration = client.post(
        "/auth/register",
        json={
            "full_name": "Loader Tester",
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert registration.status_code == 201

    headers = {
        "Authorization": f"Bearer {registration.json()['access_token']}"
    }

    profile = client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Loader Profile"}
    )

    assert profile.status_code == 201

    profile_id = profile.json()["id"]

    if activate:
        activation = client.post(
            f"/profiles/{profile_id}/activate",
            headers=headers
        )
        assert activation.status_code == 200

    return headers, profile_id


def complete_calibration(client, headers, profile_id, blink_threshold=0.18):

    started = client.post(
        f"/calibration/profiles/{profile_id}/start",
        headers=headers
    )

    assert started.status_code == 201

    session_id = started.json()["id"]

    response = client.post(
        f"/calibration/{session_id}/complete",
        headers=headers,
        json={
            "baseline_data": {
                "eye_aspect_ratio": 0.25,
                "mouth_aspect_ratio": 0.18,
                "head_position": {
                    "x": 0.55,
                    "y": 0.45
                }
            },
            "quality_score": 92.5,
            "gestures": [
                {
                    "gesture_name": "blink",
                    "threshold_value": blink_threshold,
                    "sensitivity": 1.0
                },
                {
                    "gesture_name": "mouth_open",
                    "threshold_value": 0.40,
                    "sensitivity": 1.2
                },
                {
                    "gesture_name": "head_left",
                    "threshold_value": 0.08,
                    "sensitivity": 1.0
                }
            ]
        }
    )

    assert response.status_code == 200


def get_user_id(db_session, profile_id):

    profile = db_session.get(AccessibilityProfile, profile_id)

    return profile.user_id


def test_load_completed_calibration(client, db_session):

    headers, profile_id = create_active_profile(client)

    complete_calibration(client, headers, profile_id)

    user_id = get_user_id(db_session, profile_id)

    detector = load_gesture_detector(
        db_session,
        user_id,
        profile_id
    )

    assert detector.blink_threshold == 0.18
    assert detector.mouth_threshold == 0.40
    assert detector.head_threshold == 0.08

    assert detector.neutral_nose_x == 0.55
    assert detector.neutral_nose_y == 0.45


def test_default_thresholds_when_calibration_missing(client, db_session):

    headers, profile_id = create_active_profile(client)

    user_id = get_user_id(db_session, profile_id)

    detector = load_gesture_detector(
        db_session,
        user_id,
        profile_id
    )

    assert detector.blink_threshold == 0.20
    assert detector.mouth_threshold == 0.35
    assert detector.head_threshold == 0.06


def test_inactive_profile_rejected(client, db_session):

    headers, profile_id = create_active_profile(
        client,
        email="inactive_loader@example.com",
        activate=False
    )

    user_id = get_user_id(db_session, profile_id)

    with pytest.raises(HTTPException) as exc:

        load_gesture_detector(
            db_session,
            user_id,
            profile_id
        )

    assert exc.value.status_code == 400


def test_profile_not_found(client, db_session):

    with pytest.raises(HTTPException) as exc:

        load_gesture_detector(
            db_session,
            user_id=9999,
            profile_id=9999
        )

    assert exc.value.status_code == 404
