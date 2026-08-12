"""
Suno Music Agent: calls Suno API to generate instrumental track from lyrics.
Input: lyrics, genre, mood
Output: instrumental (path to audio file in data/processed/)
"""

import asyncio
from typing import Any

from models.state import SongGenerationState
from services.suno_service import generate_music, write_placeholder_instrumental
from utils.logger import get_logger

logger = get_logger(__name__)

STEP_NAME = "suno_music_agent"


async def suno_music_agent(state: SongGenerationState) -> dict[str, Any]:
    """
    Generate instrumental track from lyrics via Suno API (suno_service).
    Input: state["lyrics"], state["genre"], state["mood"]
    Output: state["instrumental"] (path to generated audio in data/processed/)
    """
    logger.info("[%s] Step started", STEP_NAME)
    lyrics = state.get("lyrics")
    if not lyrics:
        logger.warning("[%s] No lyrics in state", STEP_NAME)
        return {"error": "No lyrics in state", "step": STEP_NAME}
    genre = state.get("genre") or "pop"
    mood = state.get("mood") or "uplifting"
    try:
        # Run sync generate_music in thread pool to avoid blocking
        instrumental_path = await asyncio.to_thread(
            generate_music,
            lyrics=lyrics,
            genre=genre,
            mood=mood,
        )
        logger.info("[%s] Step completed | instrumental=%s", STEP_NAME, instrumental_path)
        return {"instrumental": instrumental_path}
    except ValueError as e:
        if "SUNO_API_KEY" in str(e):
            logger.warning("[%s] SUNO_API_KEY not set; writing placeholder instrumental", STEP_NAME)
            instrumental_path = await asyncio.to_thread(write_placeholder_instrumental)
            return {"instrumental": instrumental_path}
        logger.exception("[%s] Step failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
    except Exception as e:
        logger.exception("[%s] Step failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
