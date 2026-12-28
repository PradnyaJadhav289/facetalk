from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.services import gesture_calibration_service

from app.database import get_db
from app.models import User
from app.schemas.calibration import (
    CalibrationComplete,
    CalibrationResponse,
    CalibrationDetail,
    GestureResponse,
    CalibrationSample,
    CALIBRATION_STAGES
)
from app.services.auth_service import get_current_user
from app.services import calibration_service


router = APIRouter(
    prefix="/calibration",
    tags=["Facial Calibration"]
)


@router.post(
    "/profiles/{profile_id}/start",
    response_model=CalibrationResponse,
    status_code=status.HTTP_201_CREATED
)
def start(
    profile_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return calibration_service.start_calibration(
        db, user.id, profile_id
    )


@router.post(
    "/{session_id}/complete",
    response_model=CalibrationDetail
)
def complete(
    session_id: int,
    data: CalibrationComplete,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    calibration = calibration_service.complete_calibration(
        db, user.id, session_id, data
    )

    gestures = calibration_service.get_gesture_thresholds(
        db, user.id, session_id
    )

    return {
        "id": calibration.id,
        "profile_id": calibration.profile_id,
        "baseline_data": calibration.baseline_data,
        "quality_score": calibration.quality_score,
        "status": calibration.status,
        "created_at": calibration.created_at,
        "completed_at": calibration.completed_at,
        "gestures": gestures
    }


@router.get(
    "/{session_id}",
    response_model=CalibrationDetail
)
def get(
    session_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    calibration = calibration_service.get_calibration(
        db, user.id, session_id
    )

    gestures = calibration_service.get_gesture_thresholds(
        db, user.id, session_id
    )

    return {
        "id": calibration.id,
        "profile_id": calibration.profile_id,
        "baseline_data": calibration.baseline_data,
        "quality_score": calibration.quality_score,
        "status": calibration.status,
        "created_at": calibration.created_at,
        "completed_at": calibration.completed_at,
        "gestures": gestures
    }


@router.get(
    "/profiles/{profile_id}/history",
    response_model=list[CalibrationResponse]
)
def history(
    profile_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return calibration_service.get_calibration_history(
        db, user.id, profile_id
    )

# --------------------------------------------------
# Phase 6: Automatic Calibration APIs
# --------------------------------------------------

@router.post("/{session_id}/samples")
def submit_calibration_sample(
    session_id: int,
    data: CalibrationSample,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return gesture_calibration_service.add_calibration_sample(
        db,
        user.id,
        session_id,
        data
    )


@router.get("/{session_id}/progress")
def calibration_progress(
    session_id: int,
    stage: str = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if stage not in CALIBRATION_STAGES:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=400,
            detail="Unsupported calibration stage"
        )

    return gesture_calibration_service.get_calibration_progress(
        db,
        user.id,
        session_id,
        stage
    )



@router.post("/{session_id}/auto-complete")
def auto_complete_calibration(
    session_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return gesture_calibration_service.complete_automatic_calibration(
        db,
        user.id,
        session_id
    )
