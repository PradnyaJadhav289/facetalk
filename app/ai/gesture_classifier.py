
class GestureClassifier:
    """
    Converts detected facial gestures into keyboard actions.
    """

    GESTURE_ACTIONS = {
        "blink": "SELECT",
        "mouth_open": "SPACE",
        "head_left": "MOVE_LEFT",
        "head_right": "MOVE_RIGHT",
        "head_up": "MOVE_UP",
        "head_down": "MOVE_DOWN",
        "neutral": "NONE",
        "no_face": "NONE",
    }

    def classify(self, gesture):
        """
        Convert a detected gesture into a keyboard action.
        """

        if gesture is None:
            return "NONE"

        return self.GESTURE_ACTIONS.get(gesture, "NONE")
