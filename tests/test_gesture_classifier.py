import pytest

from app.ai.gesture_classifier import GestureClassifier


@pytest.mark.parametrize(
    ("gesture", "action"),
    [
        ("head_up", "MOVE_UP"),
        ("head_down", "MOVE_DOWN"),
    ],
)
def test_vertical_head_gestures_map_to_movement_actions(gesture, action):
    result = GestureClassifier().classify(gesture)

    assert result == {"gesture": gesture, "action": action}
