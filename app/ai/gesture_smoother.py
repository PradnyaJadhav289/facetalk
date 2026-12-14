
from collections import deque, Counter


class GestureSmoother:

    def __init__(
        self,
        window_size=5,
        min_frames=3,
        cooldown_frames=8
    ):
        self.history = deque(maxlen=window_size)
        self.min_frames = min_frames
        self.cooldown_frames = cooldown_frames

        self.last_emitted = "neutral"
        self.cooldown_remaining = 0
        self.blink_active = False

    def smooth(self, gesture):

        if gesture is None:
            return None

        # Reduce cooldown on every incoming frame.
        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1

        # Blink: emit once until eyes reopen.
        if gesture == "blink":

            self.history.clear()
            self.last_emitted = "neutral"

            if self.blink_active:
                return None

            self.blink_active = True

            if self.cooldown_remaining > 0:
                return None

            self.cooldown_remaining = self.cooldown_frames
            return "blink"

        # A non-blink gesture means the eyes have reopened.
        self.blink_active = False

        # Majority voting for continuous gestures.
        self.history.append(gesture)

        if not self.history:
            return None

        counts = Counter(self.history)
        detected, frequency = counts.most_common(1)[0]

        if frequency < self.min_frames:
            return None

        # Prevent repeated actions while a gesture is held.
        if detected == self.last_emitted:
            return None

        self.last_emitted = detected
        return detected

    def reset(self, clear_cooldown=True):

        self.history.clear()
        self.last_emitted = "neutral"

        if clear_cooldown:
            self.cooldown_remaining = 0
            self.blink_active = False
