from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


ALLOWED_GESTURES = {
    "blink",
    "mouth_open",
    "eyebrow_raise",
    "head_left",
    "head_right",
    "head_up",
    "head_down"
}


class CalibrationStart(BaseModel):
    pass


class GestureInput(BaseModel):

    gesture_name: str

    threshold_value: float = Field(
        gt=0,
        le=10
    )

    sensitivity: float = Field(
        default=1.0,
        gt=0,
        le=3
    )

    is_enabled: bool = True

    @field_validator("gesture_name")
    @classmethod
    def validate_gesture(cls, value):
        if value not in ALLOWED_GESTURES:
            raise ValueError("Unsupported gesture name")
        return value


class CalibrationComplete(BaseModel):

    baseline_data: dict = Field(
        min_length=1
    )

    quality_score: float = Field(
        ge=0,
        le=100
    )

    gestures: list[GestureInput] = Field(
        min_length=1,
        max_length=20
    )

    @field_validator("gestures")
    @classmethod
    def validate_unique_gestures(cls, value):
        names = [gesture.gesture_name for gesture in value]

        if len(names) != len(set(names)):
            raise ValueError("Duplicate gesture names are not allowed")

        return value


class GestureResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    gesture_name: str
    threshold_value: float
    sensitivity: float
    is_enabled: bool


class CalibrationResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    profile_id: int
    baseline_data: dict
    quality_score: float | None
    status: str
    created_at: datetime
    completed_at: datetime | None


class CalibrationDetail(CalibrationResponse):

    gestures: list[GestureResponse]



# Phase 6: Automatic Calibration

CALIBRATION_STAGES = {
    "neutral",
    "eyes_open",
    "blink",
    "mouth_closed",
    "mouth_open",
    "head_left",
    "head_right",
    "head_up",
    "head_down"
}


class CalibrationSample(BaseModel):

    stage: str

    left_ear: float = Field(ge=0, le=1)
    right_ear: float = Field(ge=0, le=1)
    mouth_ratio: float = Field(ge=0, le=10)
    nose_x: float = Field(ge=0, le=1)
    nose_y: float = Field(ge=0, le=1)

    @field_validator("stage")
    @classmethod
    def validate_stage(cls, value):
        if value not in CALIBRATION_STAGES:
            raise ValueError("Unsupported calibration stage")
        return value


class CalibrationProgress(BaseModel):

    session_id: int
    status: str
    stage: str | None
    samples_collected: int
    required_samples: int
    is_stage_complete: bool
