import sys
from pathlib import Path

# Add backend directory to Python path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.gesture_smoother import GestureSmoother
from app.ai.gesture_classifier import GestureClassifier

smoother = GestureSmoother()
classifier = GestureClassifier()

test_sequence = [
    "neutral",
    "neutral",
    "neutral",
    "head_left",
    "head_left",
    "head_left",
    "neutral",
    "neutral",
    "neutral",
    "head_left",
    "head_left",
    "head_left",
    "blink",
    "neutral",
    "neutral",
    "neutral",
]

for gesture in test_sequence:

    smoothed = smoother.smooth(gesture)
    action = classifier.classify(smoothed)

    print(
        f"Raw: {gesture:12} | "
        f"Smoothed: {str(smoothed):12} | "
        f"Action: {action}"
    )
