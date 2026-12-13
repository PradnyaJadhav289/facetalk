
import numpy as np
import cv2
import mediapipe as mp
from pathlib import Path


class LandmarkDetector:
    def __init__(self, model_path=None):
        if model_path is None:
            model_path = (
                Path(__file__).resolve().parent
                / "models"
                / "face_landmarker.task"
            )
        else:
            model_path = Path(model_path)

        if not model_path.exists():
            raise FileNotFoundError(
                f"MediaPipe model not found: {model_path}"
            )

        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(model_path)
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_faces=1
        )

        self.detector = mp.tasks.vision.FaceLandmarker.create_from_options(
            options
        )
        self.last_timestamp_ms = 0

    def detect(self, frame, timestamp_ms):
        if frame is None:
            raise ValueError("Frame cannot be empty")

        timestamp_ms = int(timestamp_ms)
        if timestamp_ms <= self.last_timestamp_ms:
            timestamp_ms = self.last_timestamp_ms + 1

        self.last_timestamp_ms = timestamp_ms

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        return self.detector.detect_for_video(
            mp_image,
            timestamp_ms
        )

    def close(self):
        self.detector.close()

    @staticmethod
    def _point(landmarks, index):
        landmark = landmarks[index]
        return np.array([landmark.x, landmark.y])

    @staticmethod
    def _distance(point1, point2):
        return float(np.linalg.norm(point1 - point2))

    def calculate_ear(self, landmarks, indices):
        p1, p2, p3, p4, p5, p6 = [
            self._point(landmarks, i)
            for i in indices
        ]

        vertical1 = self._distance(p2, p6)
        vertical2 = self._distance(p3, p5)
        horizontal = self._distance(p1, p4)

        if horizontal == 0:
            return 0.0

        return (
            vertical1 + vertical2
        ) / (2.0 * horizontal)

    def calculate_mar(self, landmarks):
        upper = self._point(landmarks, 13)
        lower = self._point(landmarks, 14)
        left = self._point(landmarks, 78)
        right = self._point(landmarks, 308)

        horizontal = self._distance(left, right)

        if horizontal == 0:
            return 0.0

        vertical = self._distance(upper, lower)

        return vertical / horizontal

    def extract_metrics(self, landmarks):

        left_ear = self.calculate_ear(
            landmarks,
            [33, 160, 158, 133, 153, 144]
        )

        right_ear = self.calculate_ear(
            landmarks,
            [362, 385, 387, 263, 373, 380]
        )

        mouth_ratio = self.calculate_mar(landmarks)

        nose = self._point(landmarks, 1)

        return {
            "left_ear": left_ear,
            "right_ear": right_ear,
            "mouth_ratio": mouth_ratio,
            "nose_x": float(nose[0]),
            "nose_y": float(nose[1])
        }
