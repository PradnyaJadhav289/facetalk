
from sqlalchemy import select
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import KeyboardSession, GestureHistory
from app.ai.gesture_detector import GestureDetector
from app.ai.gesture_classifier import GestureClassifier
from app.ai.gesture_smoother import GestureSmoother
from app.services.gesture_calibration_service import load_gesture_detector


# Keep separate AI objects for each active keyboard session.
session_processors = {}


def process_gesture(
    db: Session,
    user_id: int,
    session_id: int,
    metrics: dict
):
    # 1. Verify keyboard session ownership and status.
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
            detail="Keyboard session is not active"
        )

    # 2. Initialize processors for this session.
    if session_id not in session_processors:
        detector = load_gesture_detector(
            db,
            user_id,
            session.profile_id
        )

        session_processors[session_id] = {
            "detector": detector,
            "smoother": GestureSmoother(),
            "classifier": GestureClassifier()
        }

    processors = session_processors[session_id]

    print(f"New gesture processor created for session: {session_id}") 
    
    # 3. Detect the facial gesture.
    detected_gesture = processors["detector"].detect(metrics)

    # 4. Smooth the detected gesture.
    smoothed_gesture = processors["smoother"].smooth(
        detected_gesture
    )

    # 5. Convert gesture into keyboard action.
    keyboard_action = processors["classifier"].classify(
        smoothed_gesture
    )

    # 6. Save only actual emitted gestures.
    if smoothed_gesture is not None:
        history = GestureHistory(
            session_id=session_id,
            detected_gesture=smoothed_gesture,
            keyboard_action=keyboard_action
        )

        db.add(history)
        db.commit()

    return {
        "detected_gesture": detected_gesture,
        "smoothed_gesture": smoothed_gesture,
        "keyboard_action": keyboard_action
    }
