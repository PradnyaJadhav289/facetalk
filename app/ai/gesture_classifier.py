
class GestureClassifier:

    GESTURE_ACTIONS = {
        "mouth_open": "SPACE",
        "head_left": "MOVE_LEFT",
        "head_right": "MOVE_RIGHT",
        "head_up": "MOVE_UP",
        "head_down": "MOVE_DOWN",
        "blink": "SELECT",
        "neutral": "NONE",
        "no_face": "NONE"
    }

    def classify(self, gesture):

        return {
            "gesture": gesture,
            "action": self.GESTURE_ACTIONS.get(
                gesture,
                "NONE"
            )
        }
