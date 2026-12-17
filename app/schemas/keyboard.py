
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
    left_ear: float = Field(ge=0)
    right_ear: float = Field(ge=0)
    mouth_ratio: float = Field(ge=0)
    nose_x: float = Field(ge=0, le=1)
    nose_y: float = Field(ge=0, le=1)


class GestureDetectionRequest(BaseModel):
    # `null` tells the server that face tracking was interrupted so it can
    # clear the smoother's previous samples.
    metrics: GestureMetrics | None = None
    sample_id: int | None = Field(default=None, ge=0)


class GestureDetectionResponse(BaseModel):
    sample_id: int | None = None
    detected_gesture: str
    smoothed_gesture: str | None = None
    keyboard_action: str
    last_smoothed_gesture: str
    last_action: str
