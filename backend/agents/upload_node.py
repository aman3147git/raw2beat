"""
Upload node: validates that state has audio_file and job_id before starting the pipeline.
Input: audio_file, job_id (in state)
Output: (no state update on success; error/step on failure)
"""

from pathlib import Path
from typing import Any

from models.state import SongGenerationState
from utils.logger import get_logger

logger = get_logger(__name__)

STEP_NAME = "upload_node"


async def upload_node(state: SongGenerationState) -> dict[str, Any]:
    """
    Validate initial state (audio_file, job_id). No-op update if valid.
    Sets error in state if validation fails.
    """
    logger.info("[%s] Step started", STEP_NAME)
    audio_file = state.get("audio_file")
    job_id = state.get("job_id")
    if not audio_file:
        logger.warning("[%s] Missing audio_file in state", STEP_NAME)
        return {"error": "Missing audio_file in state", "step": STEP_NAME}
    if not job_id:
        logger.warning("[%s] Missing job_id in state", STEP_NAME)
        return {"error": "Missing job_id in state", "step": STEP_NAME}
    path = Path(audio_file)
    if not path.exists():
        logger.warning("[%s] Audio file not found: %s", STEP_NAME, audio_file)
        return {"error": f"Audio file not found: {audio_file}", "step": STEP_NAME}
    logger.info("[%s] Step completed | job_id=%s audio_file=%s", STEP_NAME, job_id, audio_file)
    return {}
