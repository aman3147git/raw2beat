"""
File and path utilities for uploads, processed files, and outputs.
"""

import uuid
from pathlib import Path
from typing import Optional

from config import UPLOADS_DIR, PROCESSED_DIR, OUTPUTS_DIR
from utils.logger import get_logger

logger = get_logger(__name__)


def generate_job_id() -> str:
    """Generate a unique job ID for a song generation run."""
    return str(uuid.uuid4())


def get_upload_path(job_id: str, original_filename: str) -> Path:
    """
    Return path for saving an uploaded audio file.

    Args:
        job_id: Unique job identifier.
        original_filename: Original name of the uploaded file.

    Returns:
        Path in data/uploads.
    """
    ext = Path(original_filename).suffix.lower() or ".wav"
    return UPLOADS_DIR / f"{job_id}{ext}"


def get_processed_path(job_id: str, suffix: str) -> Path:
    """
    Return path for a processed file (e.g. transcript, intermediate audio).

    Args:
        job_id: Unique job identifier.
        suffix: Filename suffix (e.g. '_transcript.txt').

    Returns:
        Path in data/processed.
    """
    return PROCESSED_DIR / f"{job_id}{suffix}"


def get_output_path(job_id: str, filename: str) -> Path:
    """
    Return path for final output files (song, lyrics, cover).

    Args:
        job_id: Unique job identifier.
        filename: Output filename (e.g. final_song.mp3).

    Returns:
        Path in data/outputs.
    """
    path = OUTPUTS_DIR / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path / filename


def ensure_dir(path: Path) -> Path:
    """Create directory if it does not exist. Return path."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_unlink(path: Optional[Path]) -> None:
    """Remove file at path if it exists. Log and ignore errors."""
    if path is None:
        return
    try:
        if path.exists():
            path.unlink()
            logger.debug("Removed file: %s", path)
    except OSError as e:
        logger.warning("Could not remove %s: %s", path, e)
