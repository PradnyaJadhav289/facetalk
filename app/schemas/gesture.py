
from pydantic import BaseModel, Field


class GestureMetrics(BaseModel):
    left_ear: float = Field(ge=0, le=1)
    right_ear: float = Field(ge=0, le=1)
    mouth_ratio: float = Field(ge=0)
    nose_x: float = Field(ge=0, le=1)
    nose_y: float = Field(ge=0, le=1)


class GestureDetectionRequest(BaseModel):
    profile_id: int = Field(gt=0)
    metrics: GestureMetrics


class GestureDetectionResponse(BaseModel):
    detected_gesture: str
    keyboard_action: str
