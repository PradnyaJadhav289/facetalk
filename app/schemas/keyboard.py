
from datetime import datetime

from pydantic import BaseModel, Field


class KeyboardSessionStart(BaseModel):
    profile_id: int = Field(gt=0)


class KeyboardSessionResponse(BaseModel):
    id: int
    user_id: int
    profile_id: int
    status: str
    started_at: datetime
    ended_at: datetime | None = None

    model_config = {"from_attributes": True}


class GestureMetrics(BaseModel):
    left_ear: float = Field(ge=0, le=1)
    right_ear: float = Field(ge=0, le=1)
    mouth_ratio: float = Field(ge=0)
    nose_x: float = Field(ge=0, le=1)
    nose_y: float = Field(ge=0, le=1)


class GestureDetectionRequest(BaseModel):
    metrics: GestureMetrics


class GestureDetectionResponse(BaseModel):
    detected_gesture: str
    smoothed_gesture: str | None = None
    keyboard_action: str
