
from app.ai.gesture_smoother import GestureSmoother


def test_gesture_requires_stable_frames():
    smoother = GestureSmoother(
        window_size=3,
        min_frames=3
    )

    assert smoother.smooth("mouth_open") is None
    assert smoother.smooth("mouth_open") is None

    assert smoother.smooth("mouth_open") == "mouth_open"


def test_same_gesture_not_repeated():
    smoother = GestureSmoother(
        window_size=3,
        min_frames=3
    )

    for _ in range(3):
        smoother.smooth("blink")

    assert smoother.smooth("blink") is None


def test_reset():
    smoother = GestureSmoother()

    smoother.smooth("blink")
    smoother.reset()

    assert smoother.last_emitted == "neutral"
    assert len(smoother.history) == 0
