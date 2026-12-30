from pydantic import BaseModel, Field, field_validator


MAX_SPEECH_TEXT_LENGTH = 2000


class SpeechOptions(BaseModel):
    voice_id: str | None = Field(default=None, min_length=1, max_length=512)
    rate: int = Field(default=180, ge=80, le=350)
    volume: float = Field(default=1.0, ge=0.0, le=1.0)


class SpeechRequest(SpeechOptions):
    text: str = Field(max_length=MAX_SPEECH_TEXT_LENGTH)

    @field_validator("text")
    @classmethod
    def text_must_contain_non_whitespace(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must not be empty")
        return value


class SpeechVoice(BaseModel):
    id: str
    name: str
    language: str


class SpeechVoicesResponse(BaseModel):
    voices: list[SpeechVoice]


class SpeechSettingsResponse(BaseModel):
    language: str = "en"
    default_rate: int = 180
    minimum_rate: int = 80
    maximum_rate: int = 350
    default_volume: float = 1.0
    minimum_volume: float = 0.0
    maximum_volume: float = 1.0
    maximum_text_length: int = MAX_SPEECH_TEXT_LENGTH
    output_format: str = "audio/wav"
