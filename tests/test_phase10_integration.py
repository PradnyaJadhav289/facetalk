from uuid import uuid4
from pathlib import Path

from app.services.gesture_calibration_service import calibration_samples
from app.services.gesture_service import session_processors
from app.services import speech_service


CALIBRATION_SAMPLES = {
    "neutral": {"nose_x": 0.50, "nose_y": 0.50, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
    "eyes_open": {"nose_x": 0.50, "nose_y": 0.50, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
    "blink": {"nose_x": 0.50, "nose_y": 0.50, "left_ear": 0.10, "right_ear": 0.10, "mouth_ratio": 0.15},
    "mouth_closed": {"nose_x": 0.50, "nose_y": 0.50, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
    "mouth_open": {"nose_x": 0.50, "nose_y": 0.50, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.50},
    "head_left": {"nose_x": 0.40, "nose_y": 0.50, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
    "head_right": {"nose_x": 0.60, "nose_y": 0.50, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
    "head_up": {"nose_x": 0.50, "nose_y": 0.40, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
    "head_down": {"nose_x": 0.50, "nose_y": 0.60, "left_ear": 0.30, "right_ear": 0.30, "mouth_ratio": 0.15},
}


def test_phase10_user_communication_workflow(client, monkeypatch):
    registration = client.post(
        "/auth/register",
        json={
            "full_name": "Workflow User",
            "email": f"workflow-{uuid4().hex}@example.com",
            "password": "TestPassword@123",
        },
    )
    assert registration.status_code == 201
    auth = registration.json()
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    fetched_user = client.get("/users/me", headers=headers)
    assert fetched_user.status_code == 200
    updated_user = client.patch(
        "/users/me",
        headers=headers,
        json={"full_name": "Workflow User Updated"},
    )
    assert updated_user.status_code == 200
    assert updated_user.json()["full_name"] == "Workflow User Updated"

    profile_response = client.post(
        "/profiles/",
        headers=headers,
        json={
            "profile_name": "Workflow Profile",
            "control_settings": {
                "keyboard_layout": "qwerty",
                "sensitivity": 1.0,
                "dwell_time_ms": 1000,
                "sound_enabled": True,
            },
        },
    )
    assert profile_response.status_code == 201
    profile_id = profile_response.json()["id"]
    activation = client.post(f"/profiles/{profile_id}/activate", headers=headers)
    assert activation.status_code == 200

    started_calibration = client.post(
        f"/calibration/profiles/{profile_id}/start",
        headers=headers,
    )
    assert started_calibration.status_code == 201
    calibration_id = started_calibration.json()["id"]

    try:
        for stage, sample in CALIBRATION_SAMPLES.items():
            for _ in range(30):
                response = client.post(
                    f"/calibration/{calibration_id}/samples",
                    headers=headers,
                    json={"stage": stage, **sample},
                )
                assert response.status_code == 200
            progress = client.get(
                f"/calibration/{calibration_id}/progress",
                headers=headers,
                params={"stage": stage},
            )
            assert progress.status_code == 200
            assert progress.json()["is_stage_complete"] is True

        completed = client.post(
            f"/calibration/{calibration_id}/auto-complete",
            headers=headers,
        )
        assert completed.status_code == 200
        assert completed.json()["status"] == "completed"
        assert len(completed.json()["thresholds"]) == 3

        keyboard = client.post(
            "/keyboard/start",
            headers=headers,
            json={"profile_id": profile_id},
        )
        assert keyboard.status_code == 201
        keyboard_id = keyboard.json()["id"]
        session_processors.pop(keyboard_id, None)

        neutral_metrics = {
            "left_ear": 0.30,
            "right_ear": 0.30,
            "mouth_ratio": 0.15,
            "nose_x": 0.50,
            "nose_y": 0.50,
        }
        for sample_id in range(3):
            neutral = client.post(
                f"/keyboard/{keyboard_id}/detect",
                headers=headers,
                json={"sample_id": sample_id, "metrics": neutral_metrics},
            )
            assert neutral.status_code == 200

        detected = client.post(
            f"/keyboard/{keyboard_id}/detect",
            headers=headers,
            json={
                "sample_id": 3,
                "metrics": {
                    "left_ear": 0.10,
                    "right_ear": 0.10,
                    "mouth_ratio": 0.15,
                    "nose_x": 0.50,
                    "nose_y": 0.50,
                },
            },
        )
        assert detected.status_code == 200
        assert detected.json()["keyboard_action"] == "SELECT"

        sentence = client.post(
            f"/keyboard/{keyboard_id}/actions",
            headers=headers,
            json={"action": "SPACE"},
        )
        assert sentence.status_code == 200
        assert sentence.json()["selected_text"] == "A "

        generated = Path(__file__).parent / ".phase10-speech.wav"
        generated.write_bytes(b"mock-wav-from-offline-speech")
        spoken_text = []

        def synthesize_speech(*, text, voice_id, rate, volume):
            spoken_text.append({"text": text, "voice_id": voice_id, "rate": rate, "volume": volume})
            return str(generated)

        monkeypatch.setattr(speech_service, "synthesize_speech", synthesize_speech)
        audio = client.post(
            f"/speech/keyboard/{keyboard_id}/speak",
            headers=headers,
            json={"rate": 165, "volume": 0.8},
        )
        assert audio.status_code == 200
        assert audio.headers["content-type"] == "audio/wav"
        assert audio.content == b"mock-wav-from-offline-speech"
        assert spoken_text == [{"text": "A ", "voice_id": None, "rate": 165, "volume": 0.8}]

        backspace = client.post(f"/keyboard/{keyboard_id}/backspace", headers=headers)
        assert backspace.status_code == 200
        assert backspace.json()["selected_text"] == "A"
        cleared = client.post(f"/keyboard/{keyboard_id}/clear", headers=headers)
        assert cleared.status_code == 200
        assert cleared.json()["selected_text"] == ""

        stopped = client.post(f"/keyboard/{keyboard_id}/stop", headers=headers)
        assert stopped.status_code == 200
        assert stopped.json()["status"] == "completed"

        logged_out = client.post(
            "/auth/logout",
            json={"refresh_token": auth["refresh_token"]},
        )
        assert logged_out.status_code == 200
        refresh = client.post(
            "/auth/refresh",
            json={"refresh_token": auth["refresh_token"]},
        )
        assert refresh.status_code == 401
    finally:
        calibration_samples.pop(calibration_id, None)
        if "keyboard_id" in locals():
            session_processors.pop(keyboard_id, None)
        generated = Path(__file__).parent / ".phase10-speech.wav"
        if generated.exists():
            generated.unlink()
