"""Speech in (Whisper via the same OpenAI-compatible API) and speech out (Edge neural TTS, offline fallback)."""
from __future__ import annotations

import asyncio
import io

from . import config


def transcribe(llm, audio: bytes, filename: str = "speech.wav") -> str:
    """Speech-to-text. Groq serves Whisper free; OpenAI works too (set STT_MODEL=whisper-1)."""
    buf = io.BytesIO(audio)
    buf.name = filename
    out = llm.audio.transcriptions.create(model=config.STT_MODEL, file=buf, language="en")
    return out.text.strip()


def synthesize(text: str, voice: str | None = None) -> bytes:
    """Text-to-speech as MP3 bytes using Microsoft Edge's free neural voices."""
    import edge_tts

    async def run() -> bytes:
        chunks = []
        async for part in edge_tts.Communicate(text, voice or config.TTS_VOICE).stream():
            if part["type"] == "audio":
                chunks.append(part["data"])
        return b"".join(chunks)

    return asyncio.run(run())


def speak_local(text: str) -> None:
    """Speak through the computer's speakers. Uses offline pyttsx3 (Windows SAPI / macOS / espeak)."""
    try:
        import pyttsx3

        engine = pyttsx3.init()
        engine.setProperty("rate", 185)
        engine.say(text)
        engine.runAndWait()
    except Exception as e:  # no audio device etc.
        print(f"(could not speak: {e})")


def record_until_enter(samplerate: int = 16000) -> bytes:
    """Push-to-talk: records from the microphone until Enter is pressed, returns WAV bytes."""
    import numpy as np
    import sounddevice as sd
    import soundfile as sf

    frames = []
    with sd.InputStream(samplerate=samplerate, channels=1, dtype="int16", callback=lambda d, *_: frames.append(d.copy())):
        input("🎙  Listening... press Enter to stop.")
    buf = io.BytesIO()
    sf.write(buf, np.concatenate(frames) if frames else np.zeros((1, 1), dtype="int16"), samplerate, format="WAV")
    return buf.getvalue()
