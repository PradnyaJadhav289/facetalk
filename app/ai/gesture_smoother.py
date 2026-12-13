
from collections import deque, Counter


class GestureSmoother:

    def __init__(self, window_size=5, min_frames=3):
        self.history = deque(maxlen=window_size)
        self.min_frames = min_frames
        self.last_emitted = "neutral"

    def smooth(self, gesture):

        self.history.append(gesture)

        counts = Counter(self.history)
        detected, frequency = counts.most_common(1)[0]

        if frequency < self.min_frames:
            return None

        # Emit an action only when it changes.
        if detected == self.last_emitted:
            return None

        self.last_emitted = detected

        return detected

    def reset(self):
        self.history.clear()
        self.last_emitted = "neutral"
