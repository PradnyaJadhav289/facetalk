
from pathlib import Path


def test_face_model_exists():

    model_path = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "ai"
        / "models"
        / "face_landmarker.task"
    )

    assert model_path.exists()
    assert model_path.stat().st_size > 0
