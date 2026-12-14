
from app.ai.gesture_detector import GestureDetector


def make_metrics(
    left_ear=0.30,
    right_ear=0.30,
    mouth_ratio=0.20,
    nose_x=0.50
):
    return {
        "left_ear": left_ear,
        "right_ear": right_ear,
        "mouth_ratio": mouth_ratio,
        "nose_x": nose_x,
        "nose_y": 0.50
    }


def test_mouth_open():
    detector = GestureDetector()

    result = detector.detect(
        make_metrics(mouth_ratio=0.50)
    )

    assert result == "mouth_open"


def test_blink():
    detector = GestureDetector()

    result = detector.detect(
        make_metrics(left_ear=0.10)
    )

    assert result == "blink"


def test_head_right():
    detector = GestureDetector()
    detector.set_neutral_position(0.50,0.50)

    result = detector.detect(
        make_metrics(nose_x=0.60)
    )

    assert result == "head_right"


def test_head_left():
    detector = GestureDetector()
    detector.set_neutral_position(0.50,0.50)

    result = detector.detect(
        make_metrics(nose_x=0.40)
    )

    assert result == "head_left"


def test_neutral():
    detector = GestureDetector()
    detector.set_neutral_position(0.50,0.50)

    result = detector.detect(make_metrics())

    assert result == "neutral"


def test_no_face():
    detector = GestureDetector()

    result = detector.detect(None)

    assert result == "no_face"
