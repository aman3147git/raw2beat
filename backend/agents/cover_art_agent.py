"""
Cover Art Agent: generates album cover image from song theme using OpenAI image generation.
Input: song theme (derived from lyrics)
Output: cover_art (path to PNG)
"""

from pathlib import Path
from typing import Any

from models.state import SongGenerationState
from services.openai_service import generate_cover_art
from utils.file_utils import get_output_path
from utils.logger import get_logger

logger = get_logger(__name__)

STEP_NAME = "cover_art_agent"


def _theme_from_lyrics(lyrics: str, max_chars: int = 200) -> str:
    """Build a short theme description from lyrics for image generation."""
    if not lyrics:
        return "abstract music album cover, vibrant colors"
    lines = lyrics.strip().split("\n")
    parts = []
    total = 0
    for line in lines:
        line = line.strip()
        if line and not line.startswith("["):
            parts.append(line)
            total += len(line) + 1
            if total >= max_chars:
                break
    text = " ".join(parts)[:max_chars] if parts else "music album cover"
    return f"Album cover art inspired by: {text}"


async def cover_art_agent(state: SongGenerationState) -> dict[str, Any]:
    """
    Generate cover art from song theme (derived from lyrics) via OpenAI image generation.
    Input: state["lyrics"], state["job_id"]
    Output: state["cover_art"]
    """
    logger.info("[%s] Step started", STEP_NAME)
    lyrics = state.get("lyrics", "")
    job_id = state.get("job_id")
    if not job_id:
        logger.warning("[%s] No job_id in state", STEP_NAME)
        return {"error": "No job_id in state", "step": STEP_NAME}
    theme = _theme_from_lyrics(lyrics)
    output_path = get_output_path(job_id, "cover_art.png")
    try:
        await generate_cover_art(theme, output_path)
        logger.info("[%s] Step completed | cover_art=%s", STEP_NAME, output_path)
        return {"cover_art": str(output_path)}
    except Exception as e:
        logger.exception("[%s] Step failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
