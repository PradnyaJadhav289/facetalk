
import cv2
import time
import sys
from pathlib import Path

import mediapipe as mp

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ai.face_detector import FaceDetector


MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "ai"
    / "models"
    / "face_landmarker.task"
)


def draw_landmarks(frame, landmarks):
    height, width = frame.shape[:2]

    contour_connections = (
        mp.tasks.vision.FaceLandmarksConnections.FACE_LANDMARKS_CONTOURS
    )

    for connection in contour_connections:
        start = landmarks[connection.start]
        end = landmarks[connection.end]

        x1 = int(start.x * width)
        y1 = int(start.y * height)

        x2 = int(end.x * width)
        y2 = int(end.y * height)

        cv2.line(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            1
        )

    # Draw selected landmark points.
    for index in [1, 33, 133, 263, 362, 61, 291]:
        point = landmarks[index]

        x = int(point.x * width)
        y = int(point.y * height)

        cv2.circle(
            frame,
            (x, y),
            2,
            (0, 0, 255),
            -1
        )


def main():
    if not MODEL_PATH.exists():
        print(f"ERROR: MediaPipe model not found: {MODEL_PATH}")
        return

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print("ERROR: Webcam unavailable")
        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

    detector = None

    try:
        detector = FaceDetector(str(MODEL_PATH))

        start_time = time.perf_counter()
        frame_count = 0

        print("FaceType FaceLandmarker started")
        print("Press Q to exit")

        while True:

            ret, frame = camera.read()

            if not ret:
                print("Camera frame failed")
                break

            landmarks = detector.detect(frame)

            frame_count += 1

            if landmarks is not None:
                draw_landmarks(frame, landmarks)

                status = "Face Detected"
                color = (0, 255, 0)

            else:

                status = "No Face Detected"
                color = (0, 0, 255)

            elapsed = time.perf_counter() - start_time

            fps = (
                frame_count / elapsed
                if elapsed > 0 else 0
            )

            cv2.putText(
                frame,
                status,
                (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2
            )

            cv2.putText(
                frame,
                f"FPS: {fps:.1f}",
                (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 0),
                2
            )

            cv2.imshow(
                "FaceType - MediaPipe Tasks",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        cv2.destroyAllWindows()

        if detector is not None:
            detector.close()

        print("FaceType camera stopped")


if __name__ == "__main__":
    main()
