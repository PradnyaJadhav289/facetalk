
class GestureDetector:

    def __init__(
        self,
        blink_threshold=0.20,
        mouth_threshold=0.35,
        head_threshold=0.06,
        blink_consecutive_frames=2,
        mouth_close_threshold=0.28
    ):
        self.blink_threshold = blink_threshold
        self.mouth_threshold = mouth_threshold
        self.head_threshold = head_threshold
        self.blink_consecutive_frames = blink_consecutive_frames
        self.mouth_close_threshold = mouth_close_threshold

        self.mouth_is_open = False

        self.neutral_nose_x = None
        self.neutral_nose_y = None

    def set_neutral_position(self, nose_x, nose_y):
             self.neutral_nose_x = nose_x
             self.neutral_nose_y = nose_y

    def detect(self, metrics):

        if metrics is None:
            self.reset_blink()
            self.mouth_is_open = False
            return "no_face"

        left_ear = metrics["left_ear"]
        right_ear = metrics["right_ear"]
        mouth_ratio = metrics["mouth_ratio"]
        nose_x = metrics["nose_x"]
        nose_y = metrics["nose_y"]

        # 1. Eye blink detection
        eyes_closed = (
            left_ear < self.blink_threshold
            and right_ear < self.blink_threshold
        )

        if eyes_closed:
            self.closed_eye_frames += 1

            if (
                self.closed_eye_frames >= self.blink_consecutive_frames
                and not self.blink_emitted
            ):
                self.blink_emitted = True
                return "blink"

        else:
            self.closed_eye_frames = 0
            self.blink_emitted = False

        # Head movement
        if self.neutral_nose_x is not None and self.neutral_nose_y is not None:

            print("nose_x:", repr(nose_x), type(nose_x))
            print("neutral_nose_x:", repr(self.neutral_nose_x), type(self.neutral_nose_x))
            print("nose_y:", repr(nose_y), type(nose_y))
            print("neutral_nose_y:", repr(self.neutral_nose_y), type(self.neutral_nose_y))

            difference_x = nose_x - self.neutral_nose_x
            difference_y = nose_y - self.neutral_nose_y

            if difference_x > self.head_threshold:
                return "head_right"

            if difference_x < -self.head_threshold:
                return "head_left"

            if difference_y < -self.head_threshold:
               return "head_up"

            if difference_y > self.head_threshold:
                return "head_down"
        return "neutral"

    def reset_blink(self):
        self.closed_eye_frames = 0
        self.blink_emitted = False
