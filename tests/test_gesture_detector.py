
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




def test_apply_calibration_updates_thresholds():
    detector = GestureDetector()

    baseline_data = {
        "eye_aspect_ratio": 0.25,
        "mouth_aspect_ratio": 0.18,
        "head_position": {
            "x": 0.55,
            "y": 0.45
        }
    }

    class MockGesture:
        def __init__(self, name, threshold, sensitivity=1.0, enabled=True):
            self.gesture_name = name
            self.threshold_value = threshold
            self.sensitivity = sensitivity
            self.is_enabled = enabled

    gestures = [
        MockGesture("blink", 0.18),
        MockGesture("mouth_open", 0.40),
        MockGesture("head_left", 0.08)
    ]

    detector.apply_calibration(baseline_data, gestures)

    assert detector.blink_threshold == 0.18
    assert detector.mouth_threshold == 0.40
    assert detector.head_threshold == 0.08

    assert detector.neutral_nose_x == 0.55
    assert detector.neutral_nose_y == 0.45


def test_apply_calibration_ignores_disabled_gestures():
    detector = GestureDetector()

    class MockGesture:
        def __init__(self, name, threshold, enabled=True):
            self.gesture_name = name
            self.threshold_value = threshold
            self.sensitivity = 1.0
            self.is_enabled = enabled

    gestures = [
        MockGesture("blink", 0.15, enabled=False)
    ]

    detector.apply_calibration({}, gestures)

    assert detector.blink_threshold == detector.default_blink_threshold


def test_reset_thresholds():
    detector = GestureDetector()

    detector.blink_threshold = 0.15
    detector.mouth_threshold = 0.45
    detector.head_threshold = 0.10

    detector.reset_thresholds()

    assert detector.blink_threshold == detector.default_blink_threshold
    assert detector.mouth_threshold == detector.default_mouth_threshold
    assert detector.head_threshold == detector.default_head_threshold


def test_higher_blink_sensitivity():
    detector = GestureDetector()

    class MockGesture:
        gesture_name = "blink"
        threshold_value = 0.20
        sensitivity = 1.5
        is_enabled = True

    detector.apply_calibration({}, [MockGesture()])

    result = detector.detect(
        make_metrics(left_ear=0.25, right_ear=0.30)
    )

    assert detector.blink_threshold == 0.20
    assert detector.blink_sensitivity == 1.5
    assert result == "blink"


def test_higher_mouth_sensitivity():
    detector = GestureDetector()

    class MockGesture:
        gesture_name = "mouth_open"
        threshold_value = 0.40
        sensitivity = 2.0
        is_enabled = True

    detector.apply_calibration({}, [MockGesture()])

    result = detector.detect(
        make_metrics(mouth_ratio=0.25)
    )

    assert detector.mouth_sensitivity == 2.0
    assert result == "mouth_open"


def test_higher_head_sensitivity():
    detector = GestureDetector()

    class MockGesture:
        gesture_name = "head_left"
        threshold_value = 0.10
        sensitivity = 2.0
        is_enabled = True

    detector.apply_calibration(
        {"head_position": {"x": 0.50, "y": 0.50}},
        [MockGesture()]
    )

    result = detector.detect(
        make_metrics(nose_x=0.55)
    )

    assert detector.head_sensitivity == 2.0
    assert result == "head_right"
