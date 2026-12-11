from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProfileCreate(BaseModel):

    profile_name: str = Field(
        min_length=2,
        max_length=100
    )

    control_settings: dict = Field(
        default_factory=lambda: {
            "keyboard_layout": "qwerty",
            "sensitivity": 1.0,
            "dwell_time_ms": 1000,
            "sound_enabled": True
        }
    )


class ProfileUpdate(BaseModel):

    profile_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    control_settings: dict | None = None


class ProfileResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    profile_name: str
    control_settings: dict
    is_active: bool
    created_at: datetime