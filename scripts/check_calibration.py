
from app.database import SessionLocal
from app.models import CalibrationSession, GestureThreshold

USER_ID = 7
PROFILE_ID = 5

with SessionLocal() as db:

    sessions = (
        db.query(CalibrationSession)
        .filter(
            CalibrationSession.profile_id == PROFILE_ID
        )
        .order_by(CalibrationSession.created_at.desc())
        .all()
    )

    print("\nCalibration sessions:", len(sessions))

    for session in sessions:

        print("\n------------------------")
        print("Session ID:", session.id)
        print("Profile ID:", session.profile_id)
        print("Status:", session.status)
        print("Quality:", session.quality_score)
        print("Baseline:", session.baseline_data)

        gestures = (
            db.query(GestureThreshold)
            .filter(
                GestureThreshold.session_id == session.id
            )
            .all()
        )

        for gesture in gestures:
            print(
                gesture.gesture_name,
                "| Threshold:", gesture.threshold_value,
                "| Sensitivity:", gesture.sensitivity,
                "| Enabled:", gesture.is_enabled
            )
