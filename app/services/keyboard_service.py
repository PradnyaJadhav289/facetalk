
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AccessibilityProfile, KeyboardSession
from app.services.virtual_keyboard_service import (
    create_initial_keyboard_state
)


def start_keyboard_session(
    db: Session,
    user_id: int,
    profile_id: int
):
    # Verify profile ownership
    profile = db.scalar(
        select(AccessibilityProfile).where(
            AccessibilityProfile.id == profile_id,
            AccessibilityProfile.user_id == user_id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Accessibility profile not found"
        )

    if not profile.is_active:
        raise HTTPException(
            status_code=400,
            detail="Profile is not active"
        )

    # Prevent multiple active sessions for the same profile
    active_session = db.scalar(
        select(KeyboardSession).where(
            KeyboardSession.user_id == user_id,
            KeyboardSession.profile_id == profile_id,
            KeyboardSession.status == "active"
        )
    )

    if active_session:
        raise HTTPException(
            status_code=409,
            detail="An active keyboard session already exists"
        )

    session = KeyboardSession(
        user_id=user_id,
        profile_id=profile_id,
        status="active",
        keyboard_state=create_initial_keyboard_state()
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def stop_keyboard_session(
    db: Session,
    user_id: int,
    session_id: int
):
    session = db.scalar(
        select(KeyboardSession).where(
            KeyboardSession.id == session_id,
            KeyboardSession.user_id == user_id
        )
    )

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Keyboard session not found"
        )

    if session.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Keyboard session is already stopped"
        )

    session.status = "completed"
    session.ended_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(session)
    # Clean up the session's gesture processor.
    from app.services.gesture_service import session_processors

    session_processors.pop(session_id, None)
    print(f"Session {session_id} processor removed")
    return session
