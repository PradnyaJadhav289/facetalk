
import pytest

from app.ai.gesture_classifier import GestureClassifier


@pytest.fixture
def classifier():
    return GestureClassifier()


@pytest.mark.parametrize(
    "gesture, expected_action",
    [
        ("blink", "SELECT"),
        ("mouth_open", "SPACE"),
        ("head_left", "MOVE_LEFT"),
        ("head_right", "MOVE_RIGHT"),
        ("head_up", "MOVE_UP"),
        ("head_down", "MOVE_DOWN"),
        ("neutral", "NONE"),
        ("no_face", "NONE"),
        (None, "NONE"),
        ("unknown_gesture", "NONE"),
    ],
)
def test_gesture_classification(classifier, gesture, expected_action):
    result = classifier.classify(gesture)

    assert result == expected_action
