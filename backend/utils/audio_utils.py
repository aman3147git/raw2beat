"""
Audio utilities: format detection, validation, and FFmpeg helpers.
"""

from pathlib import Path
from typing import Tuple

from utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".webm"}


def is_allowed_audio(path: Path) -> bool:
    """Check if file has an allowed audio extension."""
    return path.suffix.lower() in ALLOWED_EXTENSIONS


def get_audio_info(path: Path) -> Tuple[bool, str]:
    """
    Basic validation that file exists and has allowed extension.

    Returns:
        (is_valid, error_message)
    """
    if not path.exists():
        return False, "File not found"
    if not path.is_file():
        return False, "Path is not a file"
    if not is_allowed_audio(path):
        return False, f"Unsupported format. Allowed: {ALLOWED_EXTENSIONS}"
    return True, ""
