"""
Lyrics Agent: converts transcript into structured song lyrics using OpenAI GPT.
Input: transcript, (optional) genre, mood
Output: lyrics
"""

from typing import Any

from models.state import SongGenerationState
from services.openai_service import generate_lyrics
from utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_GENRE = "pop"
DEFAULT_MOOD = "uplifting"
STEP_NAME = "lyrics_agent"


async def lyrics_agent(state: SongGenerationState) -> dict[str, Any]:
    """
    Generate structured song lyrics (Verse, Chorus, Bridge) from transcript via OpenAI GPT.
    Input: state["transcript"], state["genre"], state["mood"]
    Output: state["lyrics"], state["genre"], state["mood"]
    """
    logger.info("[%s] Step started", STEP_NAME)
    transcript = state.get("transcript")
    if not transcript:
        logger.warning("[%s] No transcript in state", STEP_NAME)
        return {"error": "No transcript in state", "step": STEP_NAME}
    genre = state.get("genre") or DEFAULT_GENRE
    mood = state.get("mood") or DEFAULT_MOOD
    try:
        lyrics = await generate_lyrics(transcript, genre=genre, mood=mood)
        logger.info("[%s] Step completed | lyrics length=%d chars", STEP_NAME, len(lyrics))
        return {"lyrics": lyrics, "genre": genre, "mood": mood}
    except Exception as e:
        logger.exception("[%s] Step failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
