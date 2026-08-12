"""
OpenAI API service: Whisper transcription, GPT lyrics, and DALL-E image generation.
"""

import base64
from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL_TRANSCRIPTION,
    OPENAI_MODEL_LYRICS,
    OPENAI_MODEL_IMAGE,
)
from utils.logger import get_logger

logger = get_logger(__name__)

_client: Optional[AsyncOpenAI] = None


def get_openai_client() -> AsyncOpenAI:
    """Lazy-initialize and return AsyncOpenAI client."""
    global _client
    if _client is None:
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in environment")
        _client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    return _client


async def transcribe_audio(audio_path: Path) -> str:
    """
    Transcribe audio file using OpenAI Whisper API.

    Args:
        audio_path: Path to audio file (.wav, .mp3, etc.).

    Returns:
        Transcript text.

    Raises:
        ValueError: If API key missing or file invalid.
        openai.APIError: On API errors.
    """
    client = get_openai_client()
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    with open(audio_path, "rb") as f:
        response = await client.audio.transcriptions.create(
            model=OPENAI_MODEL_TRANSCRIPTION,
            file=f,
            response_format="text",
        )

    # response_format="text" returns a string directly in some SDK versions
    transcript = response if isinstance(response, str) else getattr(response, "text", str(response))
    logger.info("Transcription completed for %s", audio_path.name)
    return transcript


async def generate_lyrics(transcript: str, genre: str = "pop", mood: str = "uplifting") -> str:
    """
    Generate structured song lyrics from transcript using LangChain + OpenAI GPT.

    Args:
        transcript: Raw transcript from voice note.
        genre: Music genre hint.
        mood: Mood hint.

    Returns:
        Lyrics with Verse, Chorus, Bridge sections.
    """
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage

    llm = ChatOpenAI(
        model=OPENAI_MODEL_LYRICS,
        temperature=0.8,
        api_key=OPENAI_API_KEY,
    )
    prompt = f"""You are a professional songwriter. Convert the following voice note transcript into structured song lyrics.

Transcript:
{transcript}

Requirements:
- Genre: {genre}
- Mood: {mood}
- Language: Write the lyrics in HINGLISH only. Hinglish = Hindi + English mixed, written in Roman/Latin script (e.g. "tujhse milna", "mera dil", "enough for me"). Do NOT use Urdu, do NOT use Devanagari script. Use everyday Hindi words in Roman script mixed with English where natural.
- Output format: Use clear section labels exactly as follows:
  [Verse]
  (lyrics here)

  [Chorus]
  (lyrics here)

  [Bridge]
  (lyrics here)

You may include multiple verses. Keep the chorus consistent. Output only the lyrics with section labels, no extra commentary."""

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    lyrics = response.content if hasattr(response, "content") else str(response)
    lyrics = (lyrics or "").strip()
    logger.info("Lyrics generated (%d chars)", len(lyrics))
    return lyrics


async def generate_cover_art(theme_description: str, output_path: Path) -> None:
    """
    Generate album cover image using DALL-E and save to file.

    Args:
        theme_description: Description of the song theme for the image.
        output_path: Where to save the PNG image.
    """
    client = get_openai_client()
    prompt = f"Album cover art, square format, professional, music theme: {theme_description}"
    response = await client.images.generate(
        model=OPENAI_MODEL_IMAGE,
        prompt=prompt,
        size="1024x1024",
        quality="standard",
        n=1,
        response_format="b64_json",
    )
    data = response.data[0]
    if not data.b64_json:
        raise ValueError("No image data in response")
    image_bytes = base64.b64decode(data.b64_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image_bytes)
    logger.info("Cover art saved to %s", output_path)
