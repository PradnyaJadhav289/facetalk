
import numpy as np
import pytest

from app.ai.landmark_detector import LandmarkDetector


def test_landmarker_initialization():
    detector = LandmarkDetector()

    assert detector.detector is not None

    detector.close()


def test_landmarker_processes_image():
    detector = LandmarkDetector()

    try:
        # Blank image: valid input, no face expected.
        frame = np.zeros((240, 320, 3), dtype=np.uint8)

        result = detector.detect(
            frame,
            timestamp_ms=1
        )

        assert result is not None
        assert hasattr(result, "face_landmarks")

    finally:
        detector.close()


def test_landmarker_timestamp_increases():
    detector = LandmarkDetector()

    try:
        frame = np.zeros((240, 320, 3), dtype=np.uint8)

        detector.detect(frame, 100)
        detector.detect(frame, 100)

        assert detector.last_timestamp_ms == 101

    finally:
        detector.close()
