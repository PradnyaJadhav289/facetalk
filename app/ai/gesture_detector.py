
class GestureDetector:

    def __init__(
        self,
        blink_threshold=0.20,
        mouth_threshold=0.35,
        head_threshold=0.06,
        
    ):
        self.default_blink_threshold = blink_threshold
        self.default_mouth_threshold = mouth_threshold
        self.default_head_threshold = head_threshold

        self.blink_threshold = blink_threshold
        self.mouth_threshold = mouth_threshold
        self.head_threshold = head_threshold
        self.blink_consecutive_frames = blink_consecutive_frames
        self.mouth_close_threshold = mouth_close_threshold

        self.mouth_is_open = False

        self.neutral_nose_x = None
        self.neutral_nose_y = None

        self.blink_sensitivity = 1.0
        self.mouth_sensitivity = 1.0
        self.head_sensitivity = 1.0

    def set_neutral_position(self, nose_x, nose_y):
        self.neutral_nose_x = float(nose_x)
        self.neutral_nose_y = float(nose_y)

    def apply_calibration(self, baseline_data, gestures):
        """
        Apply personalized calibration values.
        gestures should be a list of GestureThreshold records.
        """

        self.reset_thresholds()
        self.blink_sensitivity = 1.0
        self.mouth_sensitivity = 1.0
        self.head_sensitivity = 1.0

        gesture_map = {
            gesture.gesture_name: gesture
            for gesture in gestures
            if gesture.is_enabled
        }

        blink = gesture_map.get("blink")
        mouth = gesture_map.get("mouth_open")
        head = gesture_map.get("head_left")

        if blink:
            self.blink_threshold = blink.threshold_value
            self.blink_sensitivity = blink.sensitivity

        if mouth:
            self.mouth_threshold = mouth.threshold_value
            self.mouth_sensitivity = mouth.sensitivity

        if head:
            self.head_threshold = head.threshold_value
            self.head_sensitivity = head.sensitivity

        head_position = baseline_data.get("head_position", {})

        if "x" in head_position and "y" in head_position:
            self.set_neutral_position(
                head_position["x"],
                head_position["y"]
            )

    def reset_thresholds(self):
        self.blink_threshold = self.default_blink_threshold
        self.mouth_threshold = self.default_mouth_threshold
        self.head_threshold = self.default_head_threshold

        self.blink_sensitivity = 1.0
        self.mouth_sensitivity = 1.0
        self.head_sensitivity = 1.0
    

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

        effective_blink_threshold = (
        self.blink_threshold * self.blink_sensitivity
      )
        effective_mouth_threshold = (
            self.mouth_threshold / self.mouth_sensitivity
        )

        effective_head_threshold = (
             self.head_threshold / self.head_sensitivity
         )

        if mouth_ratio > effective_mouth_threshold:
            return "mouth_open"

        if (
            left_ear < effective_blink_threshold
            or right_ear < effective_blink_threshold
        ):
            return "blink"

        if (
            self.neutral_nose_x is not None
            and self.neutral_nose_y is not None
        ):
            difference_x = nose_x - self.neutral_nose_x
            difference_y = nose_y - self.neutral_nose_y

            if difference_x > effective_head_threshold:
                return "head_right"

            if difference_x < -effective_head_threshold:
                return "head_left"

            if difference_y < -effective_head_threshold:
                return "head_up"

            if difference_y > effective_head_threshold:
                return "head_down"

        return "neutral"


   
