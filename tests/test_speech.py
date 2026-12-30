import os
from threading import get_ident
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services import speech_service


class FakeEngine:
    def __init__(self, voices=None, fail_on_run=False):
        self.voices = voices or [
            SimpleNamespace(id="en-test", name="Test English", languages=[b"\x05en-US"])
        ]
        self.fail_on_run = fail_on_run
        self.properties = {}
        self.saved_text = None
        self.saved_path = None

    def getProperty(self, name):
        if name == "voices":
            return self.voices
        return self.properties.get(name)

    def setProperty(self, name, value):
        self.properties[name] = value

    def save_to_file(self, text, path):
        self.saved_text = text
        self.saved_path = path
        with open(path, "wb") as audio_file:
            audio_file.write(b"mock-wav-audio")

    def runAndWait(self):
        if self.fail_on_run:
            raise RuntimeError("mock engine failure")

    def stop(self):
        pass


def register_and_authenticate(client):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Speech Tester",
            "email": f"speech-{uuid4().hex}@example.com",
            "password": "TestPassword@123"
        }
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_keyboard_session(client, headers):
    profile = client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Speech Profile"}
    )
    assert profile.status_code == 201
    profile_id = profile.json()["id"]

    activation = client.post(
        f"/profiles/{profile_id}/activate",
        headers=headers
    )
    assert activation.status_code == 200

    session = client.post(
        "/keyboard/start",
        headers=headers,
        json={"profile_id": profile_id}
    )
    assert session.status_code == 201
    return session.json()["id"]


def test_speech_settings_requires_auth_and_returns_supported_values(client):
    unauthorized = client.get("/speech/settings")
    assert unauthorized.status_code == 401

    headers = register_and_authenticate(client)
    response = client.get("/speech/settings", headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "language": "en",
        "default_rate": 180,
        "minimum_rate": 80,
        "maximum_rate": 350,
        "default_volume": 1.0,
        "minimum_volume": 0.0,
        "maximum_volume": 1.0,
        "maximum_text_length": 2000,
        "output_format": "audio/wav"
    }


def test_voice_list_includes_english_voices_only(client, monkeypatch):
    engine = FakeEngine(voices=[
        SimpleNamespace(id="en-test", name="English voice", languages=[b"\x05en-US"]),
        SimpleNamespace(id="fr-test", name="French voice", languages=[b"\x05fr-FR"])
    ])
    monkeypatch.setattr(speech_service.pyttsx3, "init", lambda: engine)
    headers = register_and_authenticate(client)

    unauthorized = client.get("/speech/voices")
    assert unauthorized.status_code == 401

    response = client.get("/speech/voices", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "voices": [{"id": "en-test", "name": "English voice", "language": "en-us"}]
    }


def test_voice_listing_and_synthesis_share_a_dedicated_engine_thread(
    client,
    monkeypatch
):
    thread_ids = []

    def create_engine():
        thread_ids.append(get_ident())
        return FakeEngine()

    monkeypatch.setattr(speech_service.pyttsx3, "init", create_engine)
    headers = register_and_authenticate(client)

    voices = client.get("/speech/voices", headers=headers)
    speech = client.post(
        "/speech/speak",
        headers=headers,
        json={"text": "Hello", "voice_id": "en-test"}
    )

    assert voices.status_code == 200
    assert speech.status_code == 200
    assert len(thread_ids) == 2
    assert len(set(thread_ids)) == 1


def test_manual_text_speech_returns_wav_and_applies_options(client, monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(speech_service.pyttsx3, "init", lambda: engine)
    headers = register_and_authenticate(client)

    response = client.post(
        "/speech/speak",
        headers=headers,
        json={
            "text": "Hello from FaceType",
            "voice_id": "en-test",
            "rate": 210,
            "volume": 0.65
        }
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.content == b"mock-wav-audio"
    assert engine.saved_text == "Hello from FaceType"
    assert not os.path.exists(engine.saved_path)
    assert engine.properties == {
        "voice": "en-test",
        "rate": 210,
        "volume": 0.65
    }


def test_keyboard_sentence_speech_uses_existing_keyboard_state(client, monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(speech_service.pyttsx3, "init", lambda: engine)
    headers = register_and_authenticate(client)
    session_id = create_keyboard_session(client, headers)

    for action in ["SELECT", "MOVE_RIGHT", "SELECT", "SPACE"]:
        action_response = client.post(
            f"/keyboard/{session_id}/actions",
            headers=headers,
            json={"action": action}
        )
        assert action_response.status_code == 200

    response = client.post(
        f"/speech/keyboard/{session_id}/speak",
        headers=headers,
        json={"rate": 150, "volume": 0.8}
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert engine.saved_text == "AB"
    assert engine.properties["rate"] == 150
    assert engine.properties["volume"] == 0.8


@pytest.mark.parametrize("text", ["", "   ", "x" * 2001])
def test_empty_and_overlong_text_are_rejected(client, text):
    headers = register_and_authenticate(client)
    response = client.post(
        "/speech/speak",
        headers=headers,
        json={"text": text}
    )
    assert response.status_code == 422


def test_keyboard_sentence_must_not_be_empty(client, monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(speech_service.pyttsx3, "init", lambda: engine)
    headers = register_and_authenticate(client)
    session_id = create_keyboard_session(client, headers)

    response = client.post(
        f"/speech/keyboard/{session_id}/speak",
        headers=headers
    )

    assert response.status_code == 422
    assert engine.saved_text is None


def test_unavailable_voice_is_rejected(client, monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(speech_service.pyttsx3, "init", lambda: engine)
    headers = register_and_authenticate(client)

    response = client.post(
        "/speech/speak",
        headers=headers,
        json={"text": "Hello", "voice_id": "missing-voice"}
    )

    assert response.status_code == 400


def test_tts_engine_failure_returns_service_unavailable(client, monkeypatch):
    engine = FakeEngine(fail_on_run=True)
    monkeypatch.setattr(speech_service.pyttsx3, "init", lambda: engine)
    headers = register_and_authenticate(client)

    response = client.post(
        "/speech/speak",
        headers=headers,
        json={"text": "Hello"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Unable to generate speech with the offline speech engine"
    )


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/speech/speak", {"text": "Hello"}),
        ("/speech/keyboard/1/speak", None)
    ]
)
def test_speech_generation_requires_authentication(client, path, payload):
    response = client.post(path, json=payload)
    assert response.status_code == 401


def test_engine_initialization_failure_returns_service_unavailable(client, monkeypatch):
    def fail_init():
        raise RuntimeError("mock initialization failure")

    monkeypatch.setattr(speech_service.pyttsx3, "init", fail_init)
    headers = register_and_authenticate(client)

    response = client.get("/speech/voices", headers=headers)
    assert response.status_code == 503
    assert response.json()["detail"] == "Offline speech engine is unavailable"
