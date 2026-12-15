
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AccessibilityProfile,
    CalibrationSession,
    GestureThreshold
)
from app.ai.gesture_detector import GestureDetector


def load_gesture_detector(
    db: Session,
    user_id: int,
    profile_id: int
) -> GestureDetector:

    # 1. Verify profile ownership and active status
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

    # 2. Find the latest completed calibration
    calibration = db.scalar(
        select(CalibrationSession)
        .where(
            CalibrationSession.profile_id == profile_id,
            CalibrationSession.status == "completed"
        )
        .order_by(CalibrationSession.created_at.desc())
        .limit(1)
    )

    # 3. Return default detector if calibration is unavailable
    detector = GestureDetector()

    if not calibration:
        return detector

    # 4. Fetch personalized gesture thresholds
    gestures = db.scalars(
        select(GestureThreshold).where(
            GestureThreshold.session_id == calibration.id
        )
    ).all()

    # 5. Apply personalized calibration
    detector.apply_calibration(
        calibration.baseline_data,
        gestures
    )

    return detector
