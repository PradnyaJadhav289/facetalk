from app.ai.gesture_smoother import GestureSmoother


def test_blink_is_emitted_immediately():
    smoother = GestureSmoother()

    assert smoother.smooth("blink") == "blink"


def test_blink_is_not_repeated_by_closed_eye_frames():
    smoother = GestureSmoother()

    assert smoother.smooth("blink") == "blink"
    assert smoother.smooth("neutral") is None


def test_mouth_open_requires_three_frames():
    smoother = GestureSmoother()

    assert smoother.smooth("mouth_open") is None
    assert smoother.smooth("mouth_open") is None
    assert smoother.smooth("mouth_open") == "mouth_open"

def test_same_gesture_is_not_repeated():
    smoother = GestureSmoother()

    smoother.smooth("mouth_open")
    smoother.smooth("mouth_open")

    assert smoother.smooth("mouth_open") == "mouth_open"

    result = None

    for _ in range(5):
        result = smoother.smooth("mouth_open")

    assert result is None


def test_reset():
    smoother = GestureSmoother()

    smoother.smooth("mouth_open")
    smoother.reset()

    assert smoother.last_emitted == "neutral"
    assert len(smoother.history) == 0


def test_blink_cooldown():
    smoother = GestureSmoother(cooldown_frames=3)

    assert smoother.smooth("blink") == "blink"
    assert smoother.smooth("neutral") is None
    assert smoother.smooth("blink") is None

def test_blink_works_after_cooldown():
    smoother = GestureSmoother(cooldown_frames=2)

    assert smoother.smooth("blink") == "blink"

    smoother.smooth("neutral")
    smoother.smooth("neutral")

    assert smoother.smooth("blink") == "blink"


def test_held_gesture_does_not_repeat():
    smoother = GestureSmoother(window_size=3, min_frames=2)

    assert smoother.smooth("mouth_open") is None
    assert smoother.smooth("mouth_open") == "mouth_open"
    assert smoother.smooth("mouth_open") is None
    assert smoother.smooth("mouth_open") is None


def test_reset_clears_cooldown():
    smoother = GestureSmoother(cooldown_frames=10)

    assert smoother.smooth("blink") == "blink"

    smoother.reset()

    assert smoother.smooth("blink") == "blink"

