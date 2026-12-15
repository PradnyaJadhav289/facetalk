
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.keyboard import (
    KeyboardSessionStart,
    KeyboardSessionResponse
)
from app.services.auth_service import get_current_user
from app.services import keyboard_service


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
        db,
        user.id,
        data.profile_id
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
        db,
        user.id,
        session_id
    )
