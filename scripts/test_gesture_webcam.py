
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
API_INTERVAL = 0.1

MODEL_CANDIDATES = [
    BASE_DIR / "models" / "face_landmarker.task",
    BASE_DIR / "app" / "ai" / "models" / "face_landmarker.task"
]

MODEL_PATH = next(
    (path for path in MODEL_CANDIDATES if path.exists()),
    None
)

if MODEL_PATH is None:
    raise FileNotFoundError(
        "MediaPipe face_landmarker.task model not found."
    )


# API communication
metrics_queue = queue.Queue(maxsize=1)
response_lock = threading.Lock()
STOP_WORKER = object()

latest_response = {
    "sample_id": "Waiting",
    "detected_gesture": "Waiting",
    "smoothed_gesture": "Waiting",
    "last_smoothed_gesture": "Waiting",
    "keyboard_action": "Waiting",
    "last_action": "Waiting",
    "error": None
}


def submit_latest_metrics(metrics, sample_id):
    """Keep only the newest webcam sample, including face-loss events."""
    sample = {"sample_id": sample_id, "metrics": metrics}
    try:
        metrics_queue.put_nowait(sample)
        return
    except queue.Full:
        pass

    try:
        metrics_queue.get_nowait()
        metrics_queue.task_done()
    except queue.Empty:
        pass

    try:
        metrics_queue.put_nowait(sample)
    except queue.Full:
        # The worker took the queue slot between the drain and this put.
        pass


def api_worker(session_id, headers):
    global latest_response

    while True:
        sample = metrics_queue.get()

        if sample is STOP_WORKER:
            metrics_queue.task_done()
            break

        sample_id = sample["sample_id"]
        metrics = sample["metrics"]

        try:
            response = requests.post(
                f"{API_URL}/keyboard/{session_id}/detect",
                headers=headers,
                json={"sample_id": sample_id, "metrics": metrics},
                timeout=5
            )

            response.raise_for_status()
            data = response.json()

            with response_lock:
                action = data.get("keyboard_action", "NONE")
                latest_response = {
                    "sample_id": data.get("sample_id", "Waiting"),
                    "detected_gesture": data.get(
                        "detected_gesture", "Unknown"
                    ),
                    "smoothed_gesture": data.get("smoothed_gesture"),
                    "last_smoothed_gesture": data.get(
                        "last_smoothed_gesture", "Waiting"
                    ),
                    "keyboard_action": action,
                    "last_action": data.get("last_action", "Waiting"),
                    "error": None
                }

        except requests.RequestException as error:

            if error.response is not None:
                error_message = (
                    f"HTTP {error.response.status_code}: "
                    f"{error.response.text}"
                )
            else:
                error_message = str(error)

            print("API ERROR:", error_message)

            with response_lock:
                latest_response["error"] = error_message

        finally:
            metrics_queue.task_done()


def main():

    session_id = int(
        input("Enter active keyboard session ID: ")
    )

    token = getpass(
        "Enter access token: "
    ).strip()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    landmark_detector = LandmarkDetector(MODEL_PATH)

    camera = cv2.VideoCapture(
        0,
        cv2.CAP_DSHOW
    )

    if not camera.isOpened():
        landmark_detector.close()
        raise RuntimeError("Could not open webcam.")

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
    face_was_detected = False
    sample_id = 0

    print("\nFaceType webcam started.")
    print("Keep your head straight during initial calibration.")
    print("Calibration uses 30 API samples.")
    print("Press Q to exit.")

    try:

        while True:

            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame.")
                break

            frame = cv2.resize(
                frame,
                (640, 480)
            )

            timestamp_ms = int(
                time.perf_counter() * 1000
            )

            results = landmark_detector.detect(
                frame,
                timestamp_ms
            )

            face_status = "No face detected"
            metrics = None

            if results.face_landmarks:
                face_was_detected = True

                landmarks = results.face_landmarks[0]

                metrics = landmark_detector.extract_metrics(
                    landmarks
                )

                face_status = "Face detected"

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

                # Send metrics without blocking the camera loop
                current_time = time.time()

                if current_time - last_api_call >= API_INTERVAL:
                    sample_id += 1
                    submit_latest_metrics(metrics, sample_id)
                    last_api_call = current_time

                cv2.putText(
                    frame,
                    f"EAR: {metrics['left_ear']:.3f}",
                    (20, 250),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"MAR: {metrics['mouth_ratio']:.3f}",
                    (20, 280),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Nose X: {metrics['nose_x']:.3f}",
                    (20, 310),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Nose Y: {metrics['nose_y']:.3f}",
                    (20, 340),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

            else:
                # Notify the API once when tracking is interrupted. This
                # clears gesture history and avoids stale actions on resume.
                if face_was_detected:
                    sample_id += 1
                    submit_latest_metrics(None, sample_id)
                    face_was_detected = False

            # Read latest API response
            with response_lock:
                api_data = latest_response.copy()

            cv2.putText(
                frame,
                f"API sample: {api_data['sample_id']}",
                (20, 215),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                face_status,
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
                f"Smoothed: {api_data['smoothed_gesture']}",
                (20, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"Action: {api_data['keyboard_action']}",
                (20, 125),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"Last stable gesture: {api_data['last_smoothed_gesture']}",
                (20, 155),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"Last action: {api_data['last_action']}",
                (20, 185),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )

            if api_data["error"]:

                cv2.putText(
                    frame,
                    "API connection error",
                    (20, 350),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2
                )

            cv2.imshow(
                "FaceType - Webcam API Testing",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        # Stop API worker
        try:
            metrics_queue.put_nowait(STOP_WORKER)

        except queue.Full:
            try:
                metrics_queue.get_nowait()
                metrics_queue.task_done()
            except queue.Empty:
                pass

            metrics_queue.put_nowait(STOP_WORKER)

        worker.join(timeout=2)

        camera.release()
        landmark_detector.close()
        cv2.destroyAllWindows()

        print("Webcam stopped.")


if __name__ == "__main__":
    main()
