
import cv2
import time
from pathlib import Path
from app.database import SessionLocal
from app.services.gesture_calibration_service import load_gesture_detector

from app.ai.landmark_detector import LandmarkDetector
from app.ai.gesture_detector import GestureDetector
from app.ai.gesture_smoother import GestureSmoother
from app.ai.gesture_classifier import GestureClassifier


BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_CANDIDATES = [
    BASE_DIR / "models" / "face_landmarker.task",
    BASE_DIR / "app" / "ai" / "models" / "face_landmarker.task"
]

MODEL_PATH = next(
    (path for path in MODEL_CANDIDATES if path.exists()),
    None
)

if MODEL_PATH is None:
    raise FileNotFoundError("MediaPipe model not found")


def main():

    landmark_detector = LandmarkDetector(MODEL_PATH)
    smoother = GestureSmoother()

    classifier = GestureClassifier()
    
        # Get user and profile IDs
    user_id = int(input("Enter User ID: "))
    profile_id = int(input("Enter Active Profile ID: "))

# Load personalized calibration from database
    with SessionLocal() as db:
        gesture_detector = load_gesture_detector(
            db=db,
            user_id=user_id,
            profile_id=profile_id
        )
    
    print("\nPersonalized Calibration Loaded")
    print("Blink threshold:", gesture_detector.blink_threshold)
    print("Mouth threshold:", gesture_detector.mouth_threshold)
    print("Head threshold:", gesture_detector.head_threshold)

    print("Blink sensitivity:", gesture_detector.blink_sensitivity)
    print("Mouth sensitivity:", gesture_detector.mouth_sensitivity)
    print("Head sensitivity:", gesture_detector.head_sensitivity)


    landmark_detector = LandmarkDetector(MODEL_PATH)
    smoother = GestureSmoother()

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        landmark_detector.close()
        raise RuntimeError("Could not open webcam")

    neutral_samples_x = []
    neutral_samples_y = []
    neutral_ready = False

    print("Webcam gesture test started")
    print("Keep your face straight initially.")
    print("Press Q to exit.")

    try:

        while True:

            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame")
                break

            timestamp_ms = int(time.perf_counter() * 1000)

            results = landmark_detector.detect(
                frame,
                timestamp_ms
            )

            raw_gesture = "no_face"
            final_gesture = None
            metrics = None
            keyboard_action = None

            if results.face_landmarks:

                landmarks = results.face_landmarks[0]

                metrics = landmark_detector.extract_metrics(
                    landmarks
                )

                # Neutral position calibration
                if not neutral_ready:

                    neutral_samples_x.append(metrics["nose_x"])
                    neutral_samples_y.append(metrics["nose_y"])

                    if len(neutral_samples_x) >= 30:

                        neutral_x = sum(neutral_samples_x) / len(
                            neutral_samples_x
                        )

                        neutral_y = sum(neutral_samples_y) / len(
                            neutral_samples_y
                        )

                        
                        gesture_detector.set_neutral_position(neutral_x, neutral_y)

                        neutral_ready = True

                        print("Neutral head position calibrated")

                # Gesture detection
                raw_gesture = gesture_detector.detect(metrics)

                final_gesture = smoother.smooth(raw_gesture)
                keyboard_action = (
                    classifier.classify(final_gesture)
                    if final_gesture is not None
                    else None
                )

                # Draw facial landmarks
                height, width, _ = frame.shape

                for point in landmarks:

                    x = int(point.x * width)
                    y = int(point.y * height)

                    cv2.circle(
                        frame,
                        (x, y),
                        1,
                        (0, 255, 0),
                        -1
                    )

                # Display EAR and MAR values
                cv2.putText(
                    frame,
                    f"Left EAR: {metrics['left_ear']:.3f}",
                    (20, 110),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Right EAR: {metrics['right_ear']:.3f}",
                    (20, 140),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"MAR: {metrics['mouth_ratio']:.3f}",
                    (20, 170),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

            else:

                raw_gesture = gesture_detector.detect(None)
                smoother.reset(clear_cooldown=False)

            # Display gesture information
            cv2.putText(
                frame,
                f"Raw: {raw_gesture}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Action: {keyboard_action or 'Waiting'}",
                (20, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
        )

            cv2.imshow("FaceType Gesture Testing", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        landmark_detector.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
