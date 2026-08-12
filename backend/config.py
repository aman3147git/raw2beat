"""
Application configuration loaded from environment variables.
Uses python-dotenv for .env support. No secrets hardcoded.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (parent of backend/)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

# API Keys (must be set in .env)
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
SUNO_API_KEY: str = os.getenv("SUNO_API_KEY", "")

# Paths (relative to project root)
PROJECT_ROOT = _PROJECT_ROOT
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUTS_DIR = DATA_DIR / "outputs"

# Ensure directories exist on import
for d in (UPLOADS_DIR, PROCESSED_DIR, OUTPUTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# OpenAI
OPENAI_MODEL_TRANSCRIPTION = "whisper-1"
OPENAI_MODEL_LYRICS = os.getenv("OPENAI_MODEL_LYRICS", "gpt-4o-mini")
OPENAI_MODEL_IMAGE = os.getenv("OPENAI_MODEL_IMAGE", "dall-e-3")

# Suno API (base URL; no trailing slash)
SUNO_API_BASE_URL = os.getenv("SUNO_API_BASE_URL", "https://api.sunoapi.org")

# App
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".webm"}
