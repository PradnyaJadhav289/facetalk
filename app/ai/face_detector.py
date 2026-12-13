
import cv2
import mediapipe as mp


class FaceDetector:

    def __init__(self, model_path: str):
        self.model_path = model_path

        BaseOptions = mp.tasks.BaseOptions
        FaceLandmarker = mp.tasks.vision.FaceLandmarker
        FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
        RunningMode = mp.tasks.vision.RunningMode

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=model_path
            ),
            running_mode=RunningMode.IMAGE,
            num_faces=1
        )

        self.landmarker = FaceLandmarker.create_from_options(
            options
        )

    def detect(self, frame):
        if frame is None:
            raise ValueError("Frame cannot be empty")

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        result = self.landmarker.detect(mp_image)

        if not result.face_landmarks:
            return None

        return result.face_landmarks[0]

    def close(self):
        self.landmarker.close()
