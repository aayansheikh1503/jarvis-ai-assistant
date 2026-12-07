import os
from pathlib import Path

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3-turbo")
TTS_VOICE = os.getenv("TTS_VOICE", "en-IN-PrabhatNeural")
DATA_DIR = Path(os.getenv("JARVIS_DATA_DIR", Path.home() / ".jarvis"))
USER_NAME = os.getenv("JARVIS_USER", "sir")
