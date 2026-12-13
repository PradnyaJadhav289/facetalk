from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AccessibilityProfile,
    CalibrationSession,
    GestureThreshold
)

from app.schemas.calibration import CalibrationComplete


def start_calibration(
    db: Session,
    user_id: int,
    profile_id: int
):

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
            detail="Activate the profile before calibration"
        )

    session = CalibrationSession(
        profile_id=profile_id,
        baseline_data={},
        status="pending"
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def complete_calibration(
    db: Session,
    user_id: int,
    session_id: int,
    data: CalibrationComplete
):

    calibration = db.scalar(
        select(CalibrationSession)
        .join(
            AccessibilityProfile,
            CalibrationSession.profile_id == AccessibilityProfile.id
        )
        .where(
            CalibrationSession.id == session_id,
            AccessibilityProfile.user_id == user_id
        )
    )

    if not calibration:
        raise HTTPException(
            status_code=404,
            detail="Calibration session not found"
        )

    if calibration.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Calibration session is already completed"
        )

    try:
        calibration.baseline_data = data.baseline_data
        calibration.quality_score = data.quality_score
        calibration.status = "completed"
        calibration.completed_at = datetime.now(timezone.utc)

        for gesture in data.gestures:

            threshold = GestureThreshold(
                session_id=calibration.id,
                gesture_name=gesture.gesture_name,
                threshold_value=gesture.threshold_value,
                sensitivity=gesture.sensitivity,
                is_enabled=gesture.is_enabled
            )

            db.add(threshold)

        db.commit()
        db.refresh(calibration)

    except Exception:
        db.rollback()
        raise

    return calibration


def get_calibration(
    db: Session,
    user_id: int,
    session_id: int
):

    calibration = db.scalar(
        select(CalibrationSession)
        .join(
            AccessibilityProfile,
            CalibrationSession.profile_id == AccessibilityProfile.id
        )
        .where(
            CalibrationSession.id == session_id,
            AccessibilityProfile.user_id == user_id
        )
    )

    if not calibration:
        raise HTTPException(
            status_code=404,
            detail="Calibration session not found"
        )

    return calibration


def get_calibration_history(
    db: Session,
    user_id: int,
    profile_id: int
):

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

    return db.scalars(
        select(CalibrationSession)
        .where(CalibrationSession.profile_id == profile_id)
        .order_by(CalibrationSession.created_at.desc())
    ).all()


def get_gesture_thresholds(
    db: Session,
    user_id: int,
    session_id: int
):

    calibration = get_calibration(db, user_id, session_id)

    return db.scalars(
        select(GestureThreshold)
        .where(GestureThreshold.session_id == calibration.id)
    ).all()