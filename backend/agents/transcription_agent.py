"""
Transcription Agent: converts uploaded voice note to text using OpenAI Whisper API.
Input: audio_file (path to audio)
Output: transcript
"""

from pathlib import Path
from typing import Any

from models.state import SongGenerationState
from services.openai_service import transcribe_audio
from utils.logger import get_logger

logger = get_logger(__name__)

STEP_NAME = "transcription_agent"


async def transcription_agent(state: SongGenerationState) -> dict[str, Any]:
    """
    Transcribe the uploaded audio file to text via OpenAI Whisper.
    Input: state["audio_file"]
    Output: state["transcript"]
    """
    logger.info("[%s] Step started", STEP_NAME)
    audio_file = state.get("audio_file")
    if not audio_file:
        logger.warning("[%s] No audio_file in state", STEP_NAME)
        return {"error": "No audio file in state", "step": STEP_NAME}
    path = Path(audio_file)
    if not path.exists():
        logger.warning("[%s] Audio file not found: %s", STEP_NAME, audio_file)
        return {"error": f"Audio file not found: {audio_file}", "step": STEP_NAME}
    try:
        transcript = await transcribe_audio(path)
        logger.info("[%s] Step completed | transcript length=%d chars", STEP_NAME, len(transcript))
        return {"transcript": transcript}
    except Exception as e:
        logger.exception("[%s] Step failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
