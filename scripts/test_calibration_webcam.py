import cv2
import time
import sys
import requests

from pathlib import Path
from getpass import getpass
from statistics import median


# Backend path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.ai.landmark_detector import LandmarkDetector


# Configuration
API_URL = "http://127.0.0.1:8000"
REQUIRED_SAMPLES = 30
SAMPLE_INTERVAL = 0.1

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


# Calibration stages and instructions
STAGES = [
    ("neutral", "Keep your face straight and relaxed."),
    ("eyes_open", "Keep both eyes open."),
    ("blink", "Close both eyes gently, then reopen. Repeat."),
    ("mouth_closed", "Keep your mouth closed."),
    ("mouth_open", "Open your mouth comfortably."),
    ("head_left", "Move your nose towards the LEFT of the camera frame."),
    ("head_right", "Move your nose towards the RIGHT of the camera frame."),
    ("head_up", "Move your nose UP in the camera frame."),
    ("head_down", "Move your nose DOWN in the camera frame.")
]


def is_valid_sample(stage, metrics, neutral_position=None):

    left = metrics["left_ear"]
    right = metrics["right_ear"]
    mouth = metrics["mouth_ratio"]

    # Eye validation
    if stage == "eyes_open":
        return left >= 0.20 and right >= 0.20

    if stage == "blink":
        return left < 0.20 and right < 0.20

    # Mouth validation
    if stage == "mouth_closed":
        return mouth <= 0.35

    if stage == "mouth_open":
        return mouth > 0.35

    # Head direction validation
    if neutral_position:
        neutral_x, neutral_y = neutral_position
        x = metrics["nose_x"]
        y = metrics["nose_y"]

        if stage == "head_left":
            return x < neutral_x - 0.02

        if stage == "head_right":
            return x > neutral_x + 0.02

        if stage == "head_up":
            return y < neutral_y - 0.02

        if stage == "head_down":
            return y > neutral_y + 0.02

    return True


def capture_stage(
    camera,
    detector,
    stage,
    instruction,
    neutral_position=None
):

    collected = []
    last_capture = 0

    print(f"\nStage: {stage}")
    print(instruction)
    input("Press ENTER when ready...")

    print("Capturing samples...")

    while len(collected) < REQUIRED_SAMPLES:

        success, frame = camera.read()

        if not success:
            print("Could not read webcam frame.")
            break

        frame = cv2.resize(frame, (640, 480))

        timestamp_ms = int(time.perf_counter() * 1000)

        results = detector.detect(frame, timestamp_ms)

        status_text = "No face detected"

        if results.face_landmarks:

            metrics = detector.extract_metrics(
                results.face_landmarks[0]
            )

            status_text = "Face detected"

            current_time = time.time()

            # Capture every frame during blink stage.
            # Other stages capture every 0.1 seconds.
            should_capture = (
                stage == "blink"
                or current_time - last_capture >= SAMPLE_INTERVAL
            )

            if should_capture:

                if is_valid_sample(
                    stage,
                    metrics,
                    neutral_position
                ):

                    collected.append({
                        key: round(float(value), 5)
                        for key, value in metrics.items()
                    })

                    last_capture = current_time

        cv2.putText(
            frame,
            f"Stage: {stage}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Samples: {len(collected)}/{REQUIRED_SAMPLES}",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            status_text,
            (20, 115),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.imshow("FaceType - Automatic Calibration", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            return None

    return collected


def submit_samples(session_id, stage, samples, headers):

    print(f"\nUploading {len(samples)} samples for {stage}...")

    for sample in samples:

        body = {
            "stage": stage,
            **sample
        }

        try:
            response = requests.post(
                f"{API_URL}/calibration/{session_id}/samples",
                headers=headers,
                json=body,
                timeout=10
            )

            response.raise_for_status()

        except requests.RequestException as error:
            print("API ERROR:", error)

            if error.response is not None:
                print(error.response.text)

            return False

    try:
        response = requests.get(
            f"{API_URL}/calibration/{session_id}/progress",
            params={"stage": stage},
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        progress = response.json()

        print("Progress:", progress)

        return progress["is_stage_complete"]

    except requests.RequestException as error:
        print("Progress check failed:", error)
        return False


def main():

    session_id = int(input("Enter calibration session ID: "))

    token = getpass("Enter access token: ").strip()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Check that the session is pending
    try:
        response = requests.get(
            f"{API_URL}/calibration/{session_id}",
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        if response.json()["status"] != "pending":
            print("Calibration session must be pending.")
            return

    except requests.RequestException as error:
        print("Could not verify calibration session:", error)
        return

    detector = LandmarkDetector(MODEL_PATH)

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        detector.close()
        raise RuntimeError("Could not open webcam.")

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    neutral_position = None

    try:

        print("\nFaceType Automatic Calibration Started")
        print("Complete all 9 stages.")
        print("Press Q to stop.")

        for stage, instruction in STAGES:

            samples = capture_stage(
                camera,
                detector,
                stage,
                instruction,
                neutral_position
            )

            if samples is None:
                print("Calibration stopped.")
                break

            if stage == "neutral":

                neutral_x = median(
                    [s["nose_x"] for s in samples]
                )

                neutral_y = median(
                    [s["nose_y"] for s in samples]
                )

                neutral_position = (
                    neutral_x,
                    neutral_y
                )

                print("Neutral position:", neutral_position)

            success = submit_samples(
                session_id,
                stage,
                samples,
                headers
            )

            if not success:
                print(f"Calibration failed at stage: {stage}")
                break

            print(f"{stage}: 30/30 samples collected.")

        else:
            print("\nAll nine stages completed!")
            print(
                "Now execute POST /calibration/"
                f"{session_id}/auto-complete in Swagger."
            )

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("Webcam stopped.")


if __name__ == "__main__":
    main()
