import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from fastapi import HTTPException, status

import pyttsx3


MAX_SPEECH_TEXT_LENGTH = 2000


def _initialize_tts_thread() -> None:
    if sys.platform == "win32":
        try:
            import comtypes

            # SAPI5 is COM based. Keep this apartment alive for the lifetime
            # of the dedicated worker that owns the pyttsx3 engine.
            comtypes.CoInitialize()
        except Exception:
            # Engine initialization below reports an actionable 503 if COM
            # cannot be initialized on this machine.
            pass


_tts_executor = ThreadPoolExecutor(
    max_workers=1,
    thread_name_prefix="facetype-tts",
    initializer=_initialize_tts_thread
)


def _run_on_tts_thread(function):
    return _tts_executor.submit(function).result()


def _voice_languages(voice: Any) -> list[str]:
    languages = getattr(voice, "languages", None) or []
    normalized = []

    for language in languages:
        if isinstance(language, bytes):
            language = language.decode("utf-8", errors="ignore")
        language = str(language).replace("\x00", "").replace("\x05", "")
        language = language.strip().replace("_", "-").lower()
        if language:
            normalized.append(language)

    return normalized


def _is_english_voice(voice: Any) -> bool:
    languages = _voice_languages(voice)
    if languages:
        return any(language == "en" or language.startswith("en-") for language in languages)

    # Some drivers omit locale metadata. Keep those voices selectable and let
    # the operating system choose how to render the supplied English text.
    return True


def _get_voices(engine: Any) -> list[Any]:
    voices = engine.getProperty("voices") or []
    return [voice for voice in voices if _is_english_voice(voice)]


def _stop_engine(engine: Any) -> None:
    if engine is not None:
        try:
            engine.stop()
        except Exception:
            pass


def list_english_voices() -> list[dict[str, str]]:
    return _run_on_tts_thread(_list_english_voices_locked)


def _list_english_voices_locked() -> list[dict[str, str]]:
    engine = None
    try:
        engine = pyttsx3.init()
        result = []
        for voice in _get_voices(engine):
            voice_id = str(getattr(voice, "id", ""))
            if not voice_id:
                continue
            languages = _voice_languages(voice)
            locale = next(
                (
                    language
                    for language in languages
                    if language == "en" or language.startswith("en-")
                ),
                "en"
            )
            result.append({
                "id": voice_id,
                "name": str(getattr(voice, "name", voice_id)),
                "language": locale
            })
        return result
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Offline speech engine is unavailable"
        ) from exc
    finally:
        _stop_engine(engine)


def synthesize_speech(
    text: str,
    voice_id: str | None = None,
    rate: int = 180,
    volume: float = 1.0
) -> str:
    return _run_on_tts_thread(
        lambda: _synthesize_speech_locked(text, voice_id, rate, volume)
    )


def _synthesize_speech_locked(
    text: str,
    voice_id: str | None = None,
    rate: int = 180,
    volume: float = 1.0
) -> str:
    text = text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Text must not be empty"
        )
    if len(text) > MAX_SPEECH_TEXT_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Text must be {MAX_SPEECH_TEXT_LENGTH} characters or fewer"
        )

    engine = None
    audio_path = None
    try:
        engine = pyttsx3.init()
        voices = _get_voices(engine)

        if voice_id is not None:
            selected_voice = next(
                (
                    voice
                    for voice in voices
                    if str(getattr(voice, "id", "")) == voice_id
                ),
                None
            )
            if selected_voice is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected English voice is unavailable"
                )
            engine.setProperty("voice", voice_id)

        engine.setProperty("rate", rate)
        engine.setProperty("volume", volume)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
            audio_path = audio_file.name

        engine.save_to_file(text, audio_path)
        engine.runAndWait()

        if not os.path.isfile(audio_path) or os.path.getsize(audio_path) == 0:
            raise RuntimeError("Speech engine did not produce an audio file")

        result_path = audio_path
        audio_path = None
        return result_path
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to generate speech with the offline speech engine"
        ) from exc
    finally:
        _stop_engine(engine)
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except OSError:
                pass


def remove_audio_file(path: str) -> None:
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
