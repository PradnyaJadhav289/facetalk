
from datetime import datetime, timezone
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import KeyboardSession, GestureHistory
from app.ai.gesture_classifier import GestureClassifier
from app.ai.gesture_smoother import GestureSmoother
from app.services.gesture_calibration_service import load_gesture_detector
from app.services import virtual_keyboard_service


# One processor per active keyboard session
session_processors = {}

# Number of live webcam samples used for neutral head calibration
NEUTRAL_CALIBRATION_SAMPLES = 3


def _gesture_response(
    processors,
    detected_gesture,
    smoothed_gesture=None,
    keyboard_action="NONE",
    sample_id=None
):
    if smoothed_gesture is not None:
        processors["last_smoothed_gesture"] = smoothed_gesture

    if keyboard_action != "NONE":
        processors["last_action"] = keyboard_action

    response = {
        "sample_id": sample_id,
        "detected_gesture": detected_gesture,
        "smoothed_gesture": smoothed_gesture,
        "keyboard_action": keyboard_action,
        "last_smoothed_gesture": processors["last_smoothed_gesture"],
        "last_action": processors["last_action"]
    }

    print(
        f"Sample: {response['sample_id']} | "
        f"Detected: {response['detected_gesture']} | "
        f"Smoothed: {response['smoothed_gesture']} | "
        f"Action: {response['keyboard_action']} | "
        f"Last stable gesture: {response['last_smoothed_gesture']} | "
        f"Last action: {response['last_action']}",
        flush=True
    )

    return response


def process_gesture(
    db: Session,
    user_id: int,
    session_id: int,
    metrics: dict | None,
    sample_id: int | None = None
):
    # 1. Validate keyboard session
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

    # 2. Initialize processors once per session
    if session_id not in session_processors:
        print(
            f"\nDEBUG: Initializing keyboard session {session_id}",
            flush=True
        )
        detector = load_gesture_detector(
            db=db,
            user_id=user_id,
            profile_id=session.profile_id
        )

        # Restore previously saved live calibration if available
        runtime_baseline = session.runtime_baseline or {}
        head_position = runtime_baseline.get("head_position", {})

        already_calibrated = runtime_baseline.get(
            "calibrated", False
        )

        if (
            already_calibrated
            and head_position.get("x") is not None
            and head_position.get("y") is not None
        ):
            detector.set_neutral_position(
                nose_x=float(head_position["x"]),
                nose_y=float(head_position["y"])
            )

        session_processors[session_id] = {
            "detector": detector,
            "smoother": GestureSmoother(),
            "classifier": GestureClassifier(),
            "neutral_samples_x": [],
            "neutral_samples_y": [],
            "neutral_calibrated": already_calibrated,
            "last_smoothed_gesture": "Waiting",
            "last_action": "Waiting"
        }

        print("\n--- FACETYPE SESSION INITIALIZED ---")
        print("Session ID:", session_id)
        print("User ID:", user_id)
        print("Profile ID:", session.profile_id)

        print("\n--- SAVED CALIBRATION ---")
        print("Neutral X:", detector.neutral_nose_x)
        print("Neutral Y:", detector.neutral_nose_y)
        print("Head threshold:", detector.head_threshold)
        print("Head sensitivity:", detector.head_sensitivity)

        if already_calibrated:
            print("\n--- RESTORED SESSION CALIBRATION ---")
            print("Neutral X:", detector.neutral_nose_x)
            print("Neutral Y:", detector.neutral_nose_y)
        else:
            print(
                "\nKeep your head straight. "
                "Live neutral calibration will begin."
            )

    # 3. Get session processors
    processors = session_processors[session_id]

    detector = processors["detector"]
    smoother = processors["smoother"]
    classifier = processors["classifier"]

    # The webcam client sends null metrics when the face disappears. Reset
    # transient state so a gesture cannot be completed using stale samples.
    if metrics is None:
        smoother.reset()
        processors["last_smoothed_gesture"] = "Waiting"
        processors["last_action"] = "Waiting"
        return _gesture_response(
            processors,
            "no_face",
            sample_id=sample_id
        )

    # 4. Collect live neutral head-position samples
    print(
        f"DEBUG: Calibration state = "
        f"{processors['neutral_calibrated']}",
        flush=True
    )

    if not processors["neutral_calibrated"]:
        nose_x = metrics.get("nose_x")
        nose_y = metrics.get("nose_y")

        print(
            f"DEBUG: Received coordinates: X={nose_x}, Y={nose_y}",
            flush=True
        )

        if nose_x is None or nose_y is None:
            print("DEBUG: Coordinates missing. Sample skipped.", flush=True)
            return _gesture_response(
                processors,
                "calibrating",
                sample_id=sample_id
            )

        processors["neutral_samples_x"].append(float(nose_x))
        processors["neutral_samples_y"].append(float(nose_y))
        sample_count = len(processors["neutral_samples_x"])

        print(
            f"Neutral calibration progress: "
            f"{sample_count}/{NEUTRAL_CALIBRATION_SAMPLES}",
            flush=True
        )

        if sample_count < NEUTRAL_CALIBRATION_SAMPLES:
            return _gesture_response(
                processors,
                "calibrating",
                sample_id=sample_id
            )

        # Calculate median neutral position
        neutral_x = median(processors["neutral_samples_x"])
        neutral_y = median(processors["neutral_samples_y"])

        detector.set_neutral_position(
            nose_x=neutral_x,
            nose_y=neutral_y
        )

        # 5. Persist runtime calibration in PostgreSQL
        session.runtime_baseline = {
            "head_position": {
                "x": neutral_x,
                "y": neutral_y
            },
            "calibration_samples": sample_count,
            "calibration_method": "live_neutral",
            "calibrated": True,
            "calibrated_at": datetime.now(timezone.utc).isoformat()
        }

        try:
            db.add(session)
            db.commit()
        except Exception:
            db.rollback()
            raise

        processors["neutral_calibrated"] = True

        print("\n--- LIVE HEAD CALIBRATION COMPLETED ---")
        print("Neutral X:", neutral_x)
        print("Neutral Y:", neutral_y)
        print("Samples:", sample_count)
        print("Saved to PostgreSQL successfully!")
        print("Head threshold:", detector.head_threshold)
        print("Head sensitivity:", detector.head_sensitivity)

    # Detect the raw gesture
    detected_gesture = detector.detect(metrics)

    # Get a new gesture event (only once per confirmed gesture)
    gesture_event = smoother.smooth(detected_gesture)

    # Get the current stable gesture for display
    smoothed_gesture = smoother.current_gesture

    # Trigger keyboard action only for a new gesture event
    keyboard_action = classifier.classify(gesture_event)

    # Apply only newly emitted actions. The smoother returns no event while
    # a gesture is held, preventing repeated character insertion.
    if keyboard_action != "NONE":
        virtual_keyboard_service.process_keyboard_action(
            db=db,
            user_id=user_id,
            session_id=session_id,
            action=keyboard_action
        )

    # 9. Keep the terminal and webcam display on the same response state.

    # 10. Save emitted gesture history
    if smoothed_gesture is not None:

        history = GestureHistory(
            session_id=session_id,
            detected_gesture=smoothed_gesture,
            keyboard_action=keyboard_action
        )

        try:
            db.add(history)
            db.commit()

        except Exception:
            db.rollback()
            raise

    # 11. Return API response
    return _gesture_response(
        processors,
        detected_gesture,
        smoothed_gesture,
        keyboard_action,
        sample_id
    )
