
import cv2
from pathlib import Path

from app.ai.face_detector import FaceDetector
from app.ai.landmark_detector import LandmarkDetector
from app.ai.gesture_detector import GestureDetector
from app.ai.gesture_smoother import GestureSmoother
from app.ai.gesture_classifier import GestureClassifier


MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "ai"
    / "models"
    / "face_landmarker.task"
)


def main():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"MediaPipe model not found: {MODEL_PATH}"
        )

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        raise RuntimeError(
            "Cannot open webcam. Check camera permissions."
        )

    face_detector = FaceDetector(str(MODEL_PATH))
    landmark_detector = LandmarkDetector()
    gesture_detector = GestureDetector()
    smoother = GestureSmoother()
    classifier = GestureClassifier()

    neutral_samples = []

    try:
        while True:

            success, frame = camera.read()

            if not success:
                print("Unable to read webcam frame")
                break

            frame = cv2.flip(frame, 1)

            landmarks = face_detector.detect(frame)

            if landmarks is not None:

                height, width, _ = frame.shape

                # Draw selected facial landmarks
                for index in [1, 13, 14, 33, 133, 263, 362]:
                    point = landmarks[index]

                    x = int(point.x * width)
                    y = int(point.y * height)

                    cv2.circle(
                        frame,
                        (x, y),
                        3,
                        (0, 255, 0),
                        -1
                    )

                metrics = landmark_detector.extract_metrics(
                    landmarks
                )

                # Collect initial neutral face samples
                if len(neutral_samples) < 30:
                    neutral_samples.append(metrics["nose_x"])

                    gesture = "calibrating_neutral"

                    if len(neutral_samples) == 30:
                        baseline = sum(neutral_samples) / 30
                        gesture_detector.set_neutral_position(
                            baseline
                        )

                else:
                    gesture = gesture_detector.detect(metrics)

                stable_gesture = smoother.smooth(gesture)

                if stable_gesture:
                    result = classifier.classify(stable_gesture)
                    print(result)

                cv2.putText(
                    frame,
                    f"Gesture: {gesture}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

            else:
                gesture_detector.detect(None)
                smoother.reset()

                cv2.putText(
                    frame,
                    "No face detected",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            cv2.imshow("FaceType - Facial Recognition", frame)

            # Press Q to close webcam
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        face_detector.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
