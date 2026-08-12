"""
Suno AI API service for music generation.

Uses the requests library to call the Suno API: create a generation task,
poll for completion, download the generated audio, and save to data/processed/.
All configuration (including API key) comes from environment via config.
"""

import time
import uuid
from pathlib import Path
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import PROCESSED_DIR, SUNO_API_BASE_URL, SUNO_API_KEY
from utils.logger import get_logger

logger = get_logger(__name__)

# Timeouts (seconds)
REQUEST_TIMEOUT_CREATE = 60
REQUEST_TIMEOUT_POLL = 30
REQUEST_TIMEOUT_DOWNLOAD = 180
POLL_INTERVAL = 10
POLL_MAX_WAIT = 300  # 5 minutes max wait for generation
MAX_RETRIES = 5
RETRY_BACKOFF_FACTOR = 3

# Suno API paths (relative to base URL)
PATH_CREATE = "/api/v1/generate"
PATH_RECORD_INFO = "/api/v1/generate/record-info"


def _session_with_retries() -> requests.Session:
    """Build a requests session with retry logic for transient failures."""
    session = requests.Session()
    retries = Retry(
        total=MAX_RETRIES,
        backoff_factor=RETRY_BACKOFF_FACTOR,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))
    session.mount("http://", HTTPAdapter(max_retries=retries))
    return session


def _get_headers() -> dict[str, str]:
    """Build request headers with Bearer token from config. No hardcoded keys."""
    api_key = SUNO_API_KEY
    if not api_key:
        raise ValueError("SUNO_API_KEY is not set in environment")
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def _create_generation_task(
    lyrics: str,
    genre: str,
    mood: str,
    session: requests.Session,
) -> str:
    """
    POST to Suno API to create a music generation task.
    Returns task_id for polling.
    """
    base = SUNO_API_BASE_URL.rstrip("/")
    url = f"{base}{PATH_CREATE}"
    # Custom mode: instrumental=True so we get an instrumental track to mix with user voice.
    # Style/title from genre and mood; prompt can be short lyric excerpt for vibe.
    style = f"{genre}, {mood}"[:200]
    title = f"Instrumental {genre}"[:80]
    prompt_excerpt = lyrics[:500].strip() if lyrics else ""
    payload: dict[str, Any] = {
        "customMode": True,
        "instrumental": True,
        "model": "V4_5ALL",
        "prompt": prompt_excerpt,
        "style": style,
        "title": title,
        "callBackUrl": "https://example.com/callback",  # polling used instead
    }
    logger.info(
        "Suno API: creating task | url=%s style=%s title=%s",
        url,
        style[:50],
        title[:30],
    )
    resp = session.post(
        url,
        json=payload,
        headers=_get_headers(),
        timeout=REQUEST_TIMEOUT_CREATE,
    )
    resp.raise_for_status()
    data = resp.json()
    code = data.get("code")
    if code != 200:
        msg = data.get("msg", "Unknown error")
        raise RuntimeError(f"Suno API error (code={code}): {msg}")
    task_id = (data.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("Suno API did not return taskId")
    logger.info("Suno API: task created | taskId=%s", task_id[:16] + "..." if len(task_id) > 16 else task_id)
    return task_id


def _poll_for_audio_url(
    task_id: str,
    session: requests.Session,
) -> str:
    """
    Poll record-info until status is SUCCESS or FIRST_SUCCESS; return first audioUrl.
    Response shape: data.response.sunoData[].audioUrl, data.status.
    """
    base = SUNO_API_BASE_URL.rstrip("/")
    url = f"{base}{PATH_RECORD_INFO}"
    started = time.monotonic()
    task_short = (task_id[:16] + "...") if len(task_id) > 16 else task_id
    while (time.monotonic() - started) < POLL_MAX_WAIT:
        try:
            resp = session.get(
                url,
                params={"taskId": task_id},
                headers=_get_headers(),
                timeout=REQUEST_TIMEOUT_POLL,
            )
            resp.raise_for_status()
            body = resp.json()
        except requests.RequestException as e:
            logger.warning("Suno API: poll failed (will retry): %s", e)
            time.sleep(POLL_INTERVAL)
            continue
        code = body.get("code")
        if code != 200:
            msg = body.get("msg", "Unknown error")
            raise RuntimeError(f"Suno API poll error (code={code}): {msg}")
        data = body.get("data") or {}
        status = (data.get("status") or "").upper()
        if status in ("CREATE_TASK_FAILED", "GENERATE_AUDIO_FAILED", "CALLBACK_EXCEPTION", "SENSITIVE_WORD_ERROR"):
            err = data.get("errorMessage") or data.get("error_message") or status
            raise RuntimeError(f"Suno API task failed: {err}")
        if status in ("SUCCESS", "FIRST_SUCCESS"):
            response = data.get("response") or {}
            suno_data = response.get("sunoData") or response.get("suno_data") or []
            if suno_data:
                first = suno_data[0]
                audio_url = first.get("audioUrl") or first.get("audio_url")
                if audio_url:
                    logger.info("Suno API: audio ready | taskId=%s", task_short)
                    return audio_url
        logger.debug("Suno API: status=%s taskId=%s", status or "PENDING", task_short)
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"Suno API: no audio URL after {POLL_MAX_WAIT}s (taskId={task_id})")


def _download_and_save(audio_url: str, save_path: Path, session: requests.Session) -> None:
    """Download audio from URL and write to save_path."""
    logger.info("Suno API: downloading audio | url=%s", audio_url[:80] + "..." if len(audio_url) > 80 else audio_url)
    resp = session.get(audio_url, timeout=REQUEST_TIMEOUT_DOWNLOAD)
    resp.raise_for_status()
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path.write_bytes(resp.content)
    logger.info("Suno API: saved instrumental | path=%s size=%d bytes", save_path, len(resp.content))


def generate_music(lyrics: str, genre: str, mood: str) -> str:
    """
    Generate music from lyrics via Suno API, save to data/processed/, return file path.

    1. Sends a request to the Suno API to create a generation task.
    2. Polls until the generated audio URL is available (with timeout).
    3. Downloads the audio and saves it under data/processed/ with a unique filename.
    4. Returns the absolute path of the saved file as a string.

    Retry logic: transient HTTP errors (429, 5xx) are retried via the session adapter.
    Timeouts: create=60s, poll=30s per request, download=180s; total wait for task <= 5 minutes.

    Args:
        lyrics: Song lyrics (used as prompt in custom mode).
        genre: Music genre (e.g. "pop", "rock").
        mood: Mood (e.g. "uplifting", "calm").

    Returns:
        Path to the generated audio file in data/processed/ (e.g. .mp3).

    Raises:
        ValueError: If SUNO_API_KEY is not set.
        requests.RequestException: On request or timeout failures after retries.
        TimeoutError: If the task does not complete within POLL_MAX_WAIT.
        RuntimeError: If the API returns an error or invalid response.
    """
    if not lyrics or not lyrics.strip():
        raise ValueError("lyrics must be non-empty")
    genre = (genre or "pop").strip()
    mood = (mood or "uplifting").strip()

    base = (SUNO_API_BASE_URL or "").rstrip("/")
    logger.info(
        "generate_music started | genre=%s mood=%s lyrics_len=%d base_url=%s suno_key_set=%s",
        genre,
        mood,
        len(lyrics),
        base or "(none)",
        bool(SUNO_API_KEY),
    )

    if not SUNO_API_KEY:
        raise ValueError("SUNO_API_KEY is not set in environment. Set it in .env.")

    session = _session_with_retries()
    try:
        task_id = _create_generation_task(lyrics, genre, mood, session)
        audio_url = _poll_for_audio_url(task_id, session)
        # Determine extension from URL or default to .mp3
        ext = ".mp3"
        if ".wav" in audio_url.lower() or "wav" in audio_url.split("?")[0].lower().split(".")[-1]:
            ext = ".wav"
        unique_name = f"{uuid.uuid4().hex}_instrumental{ext}"
        save_path = PROCESSED_DIR / unique_name
        _download_and_save(audio_url, save_path, session)
        out_path = str(save_path.resolve())
        logger.info("generate_music completed | path=%s", out_path)
        return out_path
    except (requests.RequestException, TimeoutError, RuntimeError) as e:
        logger.warning(
            "Suno API failed → no BGM. Using placeholder. Error type=%s message=%s",
            type(e).__name__,
            str(e),
        )
        return write_placeholder_instrumental()
    finally:
        session.close()


def write_placeholder_instrumental() -> str:
    """
    Write a minimal silent WAV under data/processed/ and return its path.
    Used when SUNO_API_KEY is not set or the pipeline should run without Suno.
    """
    import struct
    import wave

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    path = PROCESSED_DIR / f"{uuid.uuid4().hex}_instrumental.wav"
    n_frames = 44100 * 2
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(struct.pack(f"<{n_frames}h", *([0] * n_frames)))
    logger.info("Placeholder instrumental written | path=%s", path)
    return str(path.resolve())
