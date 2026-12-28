from statistics import median
from app.schemas.calibration import (
    CalibrationSample,
    CalibrationProgress
)
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AccessibilityProfile,
    CalibrationSession,
    GestureThreshold
)
from app.ai.gesture_detector import GestureDetector
from datetime import datetime, timezone


# def load_gesture_detector(
#     db: Session,
#     user_id: int,
#     profile_id: int
# ) -> GestureDetector:

#     # 1. Verify profile ownership and active status
#     profile = db.scalar(
#         select(AccessibilityProfile).where(
#             AccessibilityProfile.id == profile_id,
#             AccessibilityProfile.user_id == user_id
#         )
#     )

#     if not profile:
#         raise HTTPException(
#             status_code=404,
#             detail="Accessibility profile not found"
#         )

#     if not profile.is_active:
#         raise HTTPException(
#             status_code=400,
#             detail="Profile is not active"
#         )

#     # 2. Find the latest completed calibration
#     calibration = db.scalar(
#         select(CalibrationSession)
#         .where(
#             CalibrationSession.profile_id == profile_id,
#             CalibrationSession.status == "completed"
#         )
#         .order_by(CalibrationSession.created_at.desc())
#         .limit(1)
#     )

#     # 3. Return default detector if calibration is unavailable
#     detector = GestureDetector()

#     if not calibration:
#         return detector

#     # 4. Fetch personalized gesture thresholds
#     gestures = db.scalars(
#         select(GestureThreshold).where(
#             GestureThreshold.session_id == calibration.id
#         )
#     ).all()

#     # 5. Apply personalized calibration
#     detector.apply_calibration(
#         calibration.baseline_data,
#         gestures
#     )

#     return detector


def load_gesture_detector(
    db: Session,
    user_id: int,
    profile_id: int
) -> GestureDetector:

    print("\n--- LOADING GESTURE CALIBRATION ---", flush=True)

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

    print("Profile verified:", profile_id, flush=True)

    calibration = db.scalar(
        select(CalibrationSession)
        .where(
            CalibrationSession.profile_id == profile_id,
            CalibrationSession.status == "completed"
        )
        .order_by(CalibrationSession.created_at.desc())
        .limit(1)
    )

    detector = GestureDetector()

    if not calibration:
        print("No completed calibration found.", flush=True)
        print("Using default gesture thresholds.", flush=True)
        return detector

    print("Calibration ID:", calibration.id, flush=True)
    print("Calibration status:", calibration.status, flush=True)
    print("Baseline data:", calibration.baseline_data, flush=True)

    gestures = db.scalars(
        select(GestureThreshold).where(
            GestureThreshold.session_id == calibration.id
        )
    ).all()

    print("Gesture thresholds found:", len(gestures), flush=True)

    detector.apply_calibration(
        calibration.baseline_data,
        gestures
    )

    print("--- GESTURE CALIBRATION SUCCESSFULLY LOADED ---", flush=True)

    return detector




# --------------------------------------------------
# Phase 6: Automatic Calibration Sample Collection
# --------------------------------------------------

REQUIRED_SAMPLES = 30

# Temporary storage:
# {
#     session_id: {
#         "neutral": [sample1, sample2, ...],
#         "blink": [...]
#     }
# }

calibration_samples = {}


def _get_pending_calibration(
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

    if calibration.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Calibration session is not pending"
        )

    return calibration


def add_calibration_sample(
    db: Session,
    user_id: int,
    session_id: int,
    data: CalibrationSample
):
    # Verify session ownership and status
    _get_pending_calibration(
        db,
        user_id,
        session_id
    )

    # Initialize session storage
    if session_id not in calibration_samples:
        calibration_samples[session_id] = {}

    stage_samples = calibration_samples[session_id].setdefault(
        data.stage,
        []
    )

    # Accept only the required number of samples
    if len(stage_samples) < REQUIRED_SAMPLES:

        stage_samples.append(
            data.model_dump()
        )

    return {
        "session_id": session_id,
        "stage": data.stage,
        "samples_collected": len(stage_samples),
        "required_samples": REQUIRED_SAMPLES,
        "is_stage_complete": (
            len(stage_samples) >= REQUIRED_SAMPLES
        )
    }


def get_calibration_progress(
    db: Session,
    user_id: int,
    session_id: int,
    stage: str
):
    # Verify session ownership and status
    _get_pending_calibration(
        db,
        user_id,
        session_id
    )

    samples = calibration_samples.get(
        session_id,
        {}
    )

    collected = len(
        samples.get(stage, [])
    )

    return CalibrationProgress(
        session_id=session_id,
        status="pending",
        stage=stage,
        samples_collected=collected,
        required_samples=REQUIRED_SAMPLES,
        is_stage_complete=(
            collected >= REQUIRED_SAMPLES
        )
    )





def calculate_automatic_thresholds(session_id: int):

    samples = calibration_samples.get(session_id)

    if not samples:
        raise HTTPException(
            status_code=400,
            detail="No calibration samples found"
        )

    # Every stage must have 30 samples
    required_stages = {
        "neutral",
        "eyes_open",
        "blink",
        "mouth_closed",
        "mouth_open",
        "head_left",
        "head_right",
        "head_up",
        "head_down"
    }

    for stage in required_stages:
        collected = samples.get(stage, [])

        if len(collected) < REQUIRED_SAMPLES:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient samples for {stage}. "
                       f"Required: {REQUIRED_SAMPLES}, "
                       f"Collected: {len(collected)}"
            )

    # 1. Calculate neutral head position
    neutral_samples = samples["neutral"]

    neutral_x = median(
        [sample["nose_x"] for sample in neutral_samples]
    )

    neutral_y = median(
        [sample["nose_y"] for sample in neutral_samples]
    )

    # 2. Calculate blink threshold
    open_eye_ear = median([
        (s["left_ear"] + s["right_ear"]) / 2
        for s in samples["eyes_open"]
    ])

    closed_eye_ear = median([
        (s["left_ear"] + s["right_ear"]) / 2
        for s in samples["blink"]
    ])

    if closed_eye_ear >= open_eye_ear:
        raise HTTPException(
            status_code=400,
            detail="Blink samples are not sufficiently different "
                   "from eyes-open samples"
        )

    blink_threshold = (
        open_eye_ear + closed_eye_ear
    ) / 2

    # 3. Calculate mouth threshold
    closed_mouth_mar = median([
        s["mouth_ratio"]
        for s in samples["mouth_closed"]
    ])

    open_mouth_mar = median([
        s["mouth_ratio"]
        for s in samples["mouth_open"]
    ])

    if open_mouth_mar <= closed_mouth_mar:
        raise HTTPException(
            status_code=400,
            detail="Mouth-open samples are not sufficiently "
                   "different from mouth-closed samples"
        )

    mouth_threshold = (
        closed_mouth_mar + open_mouth_mar
    ) / 2

    # 4. Calculate head movement threshold
    left_movement = median([
        neutral_x - s["nose_x"]
        for s in samples["head_left"]
    ])

    right_movement = median([
        s["nose_x"] - neutral_x
        for s in samples["head_right"]
    ])

    up_movement = median([
        neutral_y - s["nose_y"]
        for s in samples["head_up"]
    ])

    down_movement = median([
        s["nose_y"] - neutral_y
        for s in samples["head_down"]
    ])

    movements = [
        left_movement,
        right_movement,
        up_movement,
        down_movement
    ]

    if any(movement <= 0 for movement in movements):
        raise HTTPException(
            status_code=400,
            detail="One or more head movement samples "
                   "are in the wrong direction"
        )

    # Use a conservative shared threshold because
    # GestureDetector uses one threshold for all directions.
    head_threshold = min(movements) * 0.5

    # 5. Prepare calibration result
    baseline_data = {
        "head_position": {
            "nose_x": neutral_x,
            "nose_y": neutral_y
        },
        "eye_aspect_ratio": open_eye_ear,
        "mouth_aspect_ratio": closed_mouth_mar
    }

    gestures = [
        {
            "gesture_name": "blink",
            "threshold_value": blink_threshold,
            "sensitivity": 1.0,
            "is_enabled": True
        },
        {
            "gesture_name": "mouth_open",
            "threshold_value": mouth_threshold,
            "sensitivity": 1.0,
            "is_enabled": True
        },
        {
            "gesture_name": "head_left",
            "threshold_value": head_threshold,
            "sensitivity": 1.0,
            "is_enabled": True
        }
    ]

    return {
        "baseline_data": baseline_data,
        "gestures": gestures
    }





def complete_automatic_calibration(
    db: Session,
    user_id: int,
    session_id: int
):
    calibration = _get_pending_calibration(
        db,
        user_id,
        session_id
    )

    # Calculate personalized values
    result = calculate_automatic_thresholds(session_id)

    # Save baseline
    calibration.baseline_data = result["baseline_data"]

    # Calculate a basic calibration quality score
    calibration.quality_score = 100.0

    # Save personalized gesture thresholds
    for gesture in result["gestures"]:
        db.add(
            GestureThreshold(
                session_id=session_id,
                gesture_name=gesture["gesture_name"],
                threshold_value=gesture["threshold_value"],
                sensitivity=gesture["sensitivity"],
                is_enabled=gesture["is_enabled"]
            )
        )

    # Mark calibration completed
    calibration.status = "completed"
    calibration.completed_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(calibration)
    except Exception:
        db.rollback()
        raise

    # Clear temporary samples only after successful commit
    calibration_samples.pop(session_id, None)

    return {
        "session_id": calibration.id,
        "profile_id": calibration.profile_id,
        "status": calibration.status,
        "baseline_data": calibration.baseline_data,
        "quality_score": calibration.quality_score,
        "thresholds": result["gestures"],
        "completed_at": calibration.completed_at
    }
