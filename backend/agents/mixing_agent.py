"""
Mixing Agent: uses the audio_service pipeline to mix instrumental with original voice.
Calls: convert_to_wav → normalize_audio → mix_tracks → export_final_song.
Input: audio_file (vocal), instrumental
Output: final_song (path to MP3 in data/outputs/)
"""

import asyncio
from pathlib import Path
from typing import Any

from models.state import SongGenerationState
from services.audio_service import (
    convert_to_wav,
    normalize_audio,
    produce_vocal,
    mix_tracks,
    export_final_song,
    is_placeholder_instrumental,
    export_vocal_with_effect,
)
from utils.logger import get_logger

logger = get_logger(__name__)

STEP_NAME = "mixing_agent"


async def mixing_agent(state: SongGenerationState) -> dict[str, Any]:
    """
    Run the audio pipeline: convert vocal to WAV, normalize both tracks,
    mix, and export final MP3 to data/outputs/{job_id}/final_song.mp3.

    Input: state["audio_file"], state["instrumental"], state["job_id"]
    Output: state["final_song"]
    """
    logger.info("[%s] Step started", STEP_NAME)
    audio_file = state.get("audio_file")
    instrumental = state.get("instrumental")
    job_id = state.get("job_id")

    if not audio_file:
        logger.warning("[%s] No audio_file in state", STEP_NAME)
        return {"error": "No audio file in state", "step": STEP_NAME}
    if not instrumental:
        logger.warning("[%s] No instrumental in state", STEP_NAME)
        return {"error": "No instrumental in state", "step": STEP_NAME}
    if not job_id:
        logger.warning("[%s] No job_id in state", STEP_NAME)
        return {"error": "No job_id in state", "step": STEP_NAME}

    vocal_path = Path(audio_file)
    instrumental_path = Path(instrumental)
    if not vocal_path.exists():
        logger.warning("[%s] Vocal file not found: %s", STEP_NAME, audio_file)
        return {"error": f"Vocal file not found: {audio_file}", "step": STEP_NAME}
    if not instrumental_path.exists():
        logger.warning("[%s] Instrumental file not found: %s", STEP_NAME, instrumental)
        return {"error": f"Instrumental file not found: {instrumental}", "step": STEP_NAME}

    try:
        # 1. Convert vocal to WAV (handles mp3, m4a, etc.)
        vocal_wav = await asyncio.to_thread(convert_to_wav, str(vocal_path.resolve()))
        logger.debug("[%s] Vocal converted to WAV: %s", STEP_NAME, vocal_wav)

        # 2. Produce vocal: normalize, EQ, compression so voice is balanced and ready for mix or standalone
        vocal_produced = await asyncio.to_thread(produce_vocal, vocal_wav)
        logger.debug("[%s] Vocal produced (EQ + compression)", STEP_NAME)

        # If instrumental is placeholder (no real BGM), export produced vocal with reverb/ambience for a finished sound
        if await asyncio.to_thread(is_placeholder_instrumental, str(instrumental_path.resolve())):
            logger.info("[%s] No real instrumental (Suno failed or no key); exporting vocal with reverb only", STEP_NAME)
            final_path = await asyncio.to_thread(export_vocal_with_effect, vocal_produced, job_id)
            logger.info("[%s] Step completed | final_song=%s has_bgm=False", STEP_NAME, final_path)
            return {"final_song": final_path, "has_bgm": False}
        # 3. Normalize instrumental, mix produced vocal + BGM, export final master
        instrumental_norm = await asyncio.to_thread(normalize_audio, str(instrumental_path.resolve()))
        logger.debug("[%s] Instrumental normalized", STEP_NAME)
        mixed_path = await asyncio.to_thread(mix_tracks, vocal_produced, instrumental_norm)
        logger.debug("[%s] Tracks mixed: %s", STEP_NAME, mixed_path)
        # 4. Export final MP3 to data/outputs/{job_id}/final_song.mp3
        final_path = await asyncio.to_thread(export_final_song, mixed_path, job_id)
        logger.info("[%s] Step completed | final_song=%s has_bgm=True", STEP_NAME, final_path)
        return {"final_song": final_path, "has_bgm": True}
    except FileNotFoundError as e:
        logger.exception("[%s] File not found: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
    except RuntimeError as e:
        logger.exception("[%s] Audio processing failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
    except Exception as e:
        logger.exception("[%s] Step failed: %s", STEP_NAME, e)
        return {"error": str(e), "step": STEP_NAME}
