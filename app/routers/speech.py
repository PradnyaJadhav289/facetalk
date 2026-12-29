from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from app.database import get_db
from app.models import User
from app.schemas.speech import (
    SpeechOptions,
    SpeechRequest,
    SpeechSettingsResponse,
    SpeechVoicesResponse
)
from app.services import speech_service, virtual_keyboard_service
from app.services.auth_service import get_current_user


router = APIRouter(prefix="/speech", tags=["Offline Speech"])


def _audio_response(path: str) -> FileResponse:
    return FileResponse(
        path,
        media_type="audio/wav",
        filename="speech.wav",
        background=BackgroundTask(speech_service.remove_audio_file, path)
    )


@router.get("/voices", response_model=SpeechVoicesResponse)
def get_voices(user: User = Depends(get_current_user)):
    return {"voices": speech_service.list_english_voices()}


@router.get("/settings", response_model=SpeechSettingsResponse)
def get_settings(user: User = Depends(get_current_user)):
    return SpeechSettingsResponse()


@router.post("/speak", responses={200: {"content": {"audio/wav": {}}}})
def speak_text(
    data: SpeechRequest,
    user: User = Depends(get_current_user)
):
    path = speech_service.synthesize_speech(
        text=data.text,
        voice_id=data.voice_id,
        rate=data.rate,
        volume=data.volume
    )
    return _audio_response(path)


@router.post(
    "/keyboard/{session_id}/speak",
    responses={200: {"content": {"audio/wav": {}}}}
)
def speak_keyboard_sentence(
    session_id: int,
    data: SpeechOptions | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    sentence = virtual_keyboard_service.get_sentence(
        db=db,
        user_id=user.id,
        session_id=session_id
    )
    options = data or SpeechOptions()
    path = speech_service.synthesize_speech(
        text=sentence["sentence"],
        voice_id=options.voice_id,
        rate=options.rate,
        volume=options.volume
    )
    return _audio_response(path)
