
from collections import deque, Counter


class GestureSmoother:

    def __init__(
        self,
        window_size=5,
        min_frames=3,
        cooldown_frames=5
    ):
        self.history = deque(maxlen=window_size)

        self.min_frames = min_frames
        self.cooldown_frames = cooldown_frames

        self.last_emitted = "neutral"
        self.cooldown_remaining = 0

        # Prevent repeated blink events while eyes remain closed
        self.blink_active = False

    def smooth(self, gesture):

        # A missing face breaks continuity. Do not let samples from before
        # the interruption contribute to the next gesture decision.
        if gesture is None or gesture == "no_face":
            self.reset()
            return None

        # Reduce cooldown on every incoming frame
        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1

        # Handle blink separately because it is a short gesture
        if gesture == "blink":

            self.history.clear()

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

        # Store continuous gesture
        self.history.append(gesture)

        if len(self.history) < self.min_frames:
            return None

        counts = Counter(self.history)

        detected, frequency = counts.most_common(1)[0]

        if frequency < self.min_frames:
            return None

        # Neutral resets the previous gesture state
        if detected == "neutral":

            self.last_emitted = "neutral"
            return None

        # Do not repeat the same held gesture
        if detected == self.last_emitted:
            return None

        # Emit new gesture
        self.last_emitted = detected

        return detected

    def reset(self, clear_cooldown=True):

        self.history.clear()
        self.last_emitted = "neutral"

        self.blink_active = False

        if clear_cooldown:
            self.cooldown_remaining = 0
