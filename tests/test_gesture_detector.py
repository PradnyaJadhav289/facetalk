
from app.ai.gesture_detector import GestureDetector


def make_metrics(
    left_ear=0.30,
    right_ear=0.30,
    mouth_ratio=0.20,
    nose_x=0.50,
    nose_y=0.50
):
    return {
        "left_ear": left_ear,
        "right_ear": right_ear,
        "mouth_ratio": mouth_ratio,
        "nose_x": nose_x,
        "nose_y": nose_y
    }


def test_mouth_open():
    detector = GestureDetector()

    assert detector.detect(
        make_metrics(mouth_ratio=0.50)
    ) == "mouth_open"


def test_blink_after_two_frames():
    detector = GestureDetector()

    assert detector.detect(
        make_metrics(left_ear=0.10, right_ear=0.10)
    ) == "neutral"

    assert detector.detect(
        make_metrics(left_ear=0.10, right_ear=0.10)
    ) == "blink"


def test_no_repeated_blink_while_eyes_closed():
    detector = GestureDetector()

    detector.detect(make_metrics(left_ear=0.10, right_ear=0.10))

    assert detector.detect(
        make_metrics(left_ear=0.10, right_ear=0.10)
    ) == "blink"

    assert detector.detect(
        make_metrics(left_ear=0.10, right_ear=0.10)
    ) == "neutral"


def test_new_blink_after_eyes_reopen():
    detector = GestureDetector()

    detector.detect(make_metrics(left_ear=0.10, right_ear=0.10))
    detector.detect(make_metrics(left_ear=0.10, right_ear=0.10))

    detector.detect(make_metrics())

    detector.detect(make_metrics(left_ear=0.10, right_ear=0.10))

    assert detector.detect(
        make_metrics(left_ear=0.10, right_ear=0.10)
    ) == "blink"


def test_one_eye_closed_does_not_trigger_blink():
    detector = GestureDetector()

    assert detector.detect(
        make_metrics(left_ear=0.10, right_ear=0.30)
    ) == "neutral"


def test_head_right():
    detector = GestureDetector()
    detector.set_neutral_position(0.50, 0.50)

    assert detector.detect(
        make_metrics(nose_x=0.60)
    ) == "head_right"


def test_head_right_with_horizontal_only_baseline():
    detector = GestureDetector()
    detector.set_neutral_position(0.50)

    assert detector.detect(
        make_metrics(nose_x=0.60)
    ) == "head_right"


def test_head_left():
    detector = GestureDetector()
    detector.set_neutral_position(0.50, 0.50)

    assert detector.detect(
        make_metrics(nose_x=0.40)
    ) == "head_left"


def test_head_down():
    detector = GestureDetector()
    detector.set_neutral_position(0.50, 0.50)

    assert detector.detect(
        make_metrics(nose_y=0.60)
    ) == "head_down"


def test_head_up():
    detector = GestureDetector()
    detector.set_neutral_position(0.50, 0.50)

    assert detector.detect(
        make_metrics(nose_y=0.40)
    ) == "head_up"


def test_neutral():
    detector = GestureDetector()
    detector.set_neutral_position(0.50, 0.50)

    assert detector.detect(make_metrics()) == "neutral"


def test_no_face():
    detector = GestureDetector()

    assert detector.detect(None) == "no_face"


def test_mouth_opens_above_threshold():
    detector = GestureDetector()

    assert detector.detect(
        make_metrics(mouth_ratio=0.40)
    ) == "mouth_open"


def test_mouth_remains_open_between_thresholds():
    detector = GestureDetector()

    detector.detect(make_metrics(mouth_ratio=0.40))

    assert detector.detect(
        make_metrics(mouth_ratio=0.32)
    ) == "mouth_open"


def test_mouth_closes_below_close_threshold():
    detector = GestureDetector()

    detector.detect(make_metrics(mouth_ratio=0.40))

    assert detector.detect(
        make_metrics(mouth_ratio=0.20)
    ) == "neutral"
