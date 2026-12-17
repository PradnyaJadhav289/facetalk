
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.keyboard import (
    KeyboardSessionStart,
    KeyboardSessionResponse,
    GestureDetectionRequest,
    GestureDetectionResponse
)
from app.services.auth_service import get_current_user
from app.services import keyboard_service
from app.services.gesture_service import process_gesture


router = APIRouter(
    prefix="/keyboard",
    tags=["Keyboard Sessions"]
)


@router.post(
    "/start",
    response_model=KeyboardSessionResponse,
    status_code=status.HTTP_201_CREATED
)
def start_session(
    data: KeyboardSessionStart,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return keyboard_service.start_keyboard_session(
        db=db,
        user_id=user.id,
        profile_id=data.profile_id
    )


@router.post(
    "/{session_id}/detect",
    response_model=GestureDetectionResponse
)
def detect_gesture(
    session_id: int,
    data: GestureDetectionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return process_gesture(
        db=db,
        user_id=user.id,
        session_id=session_id,
        metrics=(
            data.metrics.model_dump()
            if data.metrics is not None
            else None
        ),
        sample_id=data.sample_id
    )


@router.post(
    "/{session_id}/stop",
    response_model=KeyboardSessionResponse
)
def stop_session(
    session_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return keyboard_service.stop_keyboard_session(
        db=db,
        user_id=user.id,
        session_id=session_id
    )
