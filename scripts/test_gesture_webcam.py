
import cv2
import time
import sys
import threading
import queue
import requests

from pathlib import Path
from getpass import getpass

# Add backend directory to Python path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.ai.landmark_detector import LandmarkDetector


# Configuration
API_URL = "http://127.0.0.1:8000"
API_INTERVAL = 0.5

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


# Shared API communication
metrics_queue = queue.Queue(maxsize=1)
response_lock = threading.Lock()

latest_response = {
    "detected_gesture": "Waiting",
    "smoothed_gesture": "Waiting",
    "keyboard_action": "Waiting",
    "error": None
}


def api_worker(session_id, headers):
    global latest_response

    while True:
        metrics = metrics_queue.get()

        if metrics is None:
            metrics_queue.task_done()
            break

        try:
            response = requests.post(
                f"{API_URL}/keyboard/{session_id}/detect",
                headers=headers,
                json={"metrics": metrics},
                timeout=5
            )

            response.raise_for_status()
            data = response.json()

            with response_lock:
                latest_response = {
                    "detected_gesture": data.get(
                        "detected_gesture", "Unknown"
                    ),
                    "smoothed_gesture": data.get(
                        "smoothed_gesture", "Waiting"
                    ),
                    "keyboard_action": data.get(
                        "keyboard_action", "NONE"
                    ),
                    "error": None
                }

        except requests.RequestException as error:
            with response_lock:
                latest_response["error"] = str(error)

        finally:
            metrics_queue.task_done()


def main():
    session_id = int(input("Enter active keyboard session ID: "))
    token = getpass("Enter access token: ").strip()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    landmark_detector = LandmarkDetector(MODEL_PATH)

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        landmark_detector.close()
        raise RuntimeError("Could not open webcam")

    # Reduce webcam processing load
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    worker = threading.Thread(
        target=api_worker,
        args=(session_id, headers),
        daemon=True
    )
    worker.start()

    last_api_call = 0
    frame_count = 0

    print("\nFaceType webcam started.")
    print("API requests: approximately 2 per second.")
    print("Press Q to exit.")

    try:
        while True:
            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame.")
                break

            # Process a smaller frame
            frame = cv2.resize(frame, (640, 480))

            timestamp_ms = int(time.perf_counter() * 1000)

            results = landmark_detector.detect(
                frame,
                timestamp_ms
            )

            raw_gesture = "no_face"

            if results.face_landmarks:
                landmarks = results.face_landmarks[0]

                metrics = landmark_detector.extract_metrics(
                    landmarks
                )

                raw_gesture = "face_detected"

                # Send latest metrics without blocking webcam
                current_time = time.time()

                if current_time - last_api_call >= API_INTERVAL:
                    if metrics_queue.empty():
                        metrics_queue.put_nowait(metrics)
                        last_api_call = current_time

                # Draw only selected landmarks
                height, width, _ = frame.shape

                for index in [1, 33, 133, 263, 362, 61, 291]:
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

                cv2.putText(
                    frame,
                    f"EAR: {metrics['left_ear']:.3f}",
                    (20, 110),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"MAR: {metrics['mouth_ratio']:.3f}",
                    (20, 140),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

            else:
                raw_gesture = "no_face"

            # Read latest API response
            with response_lock:
                api_data = latest_response.copy()

            cv2.putText(
                frame,
                f"Face: {raw_gesture}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Gesture: {api_data['detected_gesture']}",
                (20, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Action: {api_data['keyboard_action']}",
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )

            if api_data["error"]:
                cv2.putText(
                    frame,
                    "API connection error",
                    (20, 175),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2
                )

            cv2.imshow("FaceType - Webcam API Testing", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        # Stop API worker
        try:
            metrics_queue.put_nowait(None)
        except queue.Full:
            try:
                metrics_queue.get_nowait()
                metrics_queue.task_done()
            except queue.Empty:
                pass
            metrics_queue.put_nowait(None)

        worker.join(timeout=2)

        camera.release()
        landmark_detector.close()
        cv2.destroyAllWindows()

        print("Webcam stopped.")


if __name__ == "__main__":
    main()
