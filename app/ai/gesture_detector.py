
class GestureDetector:

    def __init__(
        self,
        blink_threshold=0.20,
        mouth_threshold=0.35,
        head_threshold=0.06
    ):
        self.blink_threshold = blink_threshold
        self.mouth_threshold = mouth_threshold
        self.head_threshold = head_threshold

        self.neutral_nose_x = None

    def set_neutral_position(self, nose_x):
        self.neutral_nose_x = nose_x

    def detect(self, metrics):

        if metrics is None:
            return "no_face"

        left_ear = metrics["left_ear"]
        right_ear = metrics["right_ear"]
        mouth_ratio = metrics["mouth_ratio"]
        nose_x = metrics["nose_x"]

        # Mouth opening
        if mouth_ratio > self.mouth_threshold:
            return "mouth_open"

        # Eye blinking
        if (
            left_ear < self.blink_threshold
            or right_ear < self.blink_threshold
        ):
            return "blink"

        # Head movement
        if self.neutral_nose_x is not None:

            difference = nose_x - self.neutral_nose_x

            if difference > self.head_threshold:
                return "head_right"

            if difference < -self.head_threshold:
                return "head_left"

        return "neutral"
