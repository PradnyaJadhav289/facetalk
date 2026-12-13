
from pathlib import Path
from urllib.request import urlopen
import shutil

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/"
    "face_landmarker.task"
)

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "face_landmarker.task"


def main():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    if MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 0:
        print("Model already exists:", MODEL_PATH)
        return

    temporary_path = MODEL_PATH.with_suffix(".task.download")

    print("Downloading MediaPipe FaceLandmarker model...")

    try:
        with urlopen(MODEL_URL, timeout=60) as response:
            with temporary_path.open("wb") as file:
                shutil.copyfileobj(response, file)

        if temporary_path.stat().st_size == 0:
            raise RuntimeError("Downloaded model is empty")

        temporary_path.replace(MODEL_PATH)

        print("Model downloaded successfully!")
        print("Location:", MODEL_PATH)
        print("Size:", MODEL_PATH.stat().st_size, "bytes")

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    main()
