
from collections import deque, Counter


class GestureSmoother:

    def __init__(
        self,
        window_size=7,
        min_frames=2,
        cooldown_frames=5
    ):
        self.history = deque(maxlen=window_size)

        self.min_frames = min_frames
        self.cooldown_frames = cooldown_frames

        self.last_emitted = "neutral"
        self.cooldown_remaining = 0

        self.blink_active = False

        # Current confirmed gesture for continuous display
        self.current_gesture = "neutral"

    def smooth(self, gesture):

        if gesture is None or gesture == "no_face":
            self.reset()
            return None

        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1

        # Handle blink separately
        if gesture == "blink":

            self.history.clear()
            self.current_gesture = "blink"

            if self.blink_active:
                return None

            self.blink_active = True
            self.last_emitted = "blink"

            if self.cooldown_remaining > 0:
                return None

            self.cooldown_remaining = self.cooldown_frames

            return "blink"

        # Eyes reopened
        self.blink_active = False

        self.history.append(gesture)

        if len(self.history) < self.min_frames:
            return None

        counts = Counter(self.history)
        detected, frequency = counts.most_common(1)[0]

        if frequency < self.min_frames:
            return None

        # Neutral resets previous gesture state
        if detected == "neutral":
            self.current_gesture = "neutral"
            self.last_emitted = "neutral"
            return None

        # Update stable display
        self.current_gesture = detected

        # Prevent repeated events for a held gesture
        if detected == self.last_emitted:
            return None

        self.last_emitted = detected

        # Emit only a new gesture event
        return detected

    def reset(self, clear_cooldown=True):

        self.history.clear()
        self.last_emitted = "neutral"
        self.current_gesture = "neutral"

        self.blink_active = False

        if clear_cooldown:
            self.cooldown_remaining = 0
