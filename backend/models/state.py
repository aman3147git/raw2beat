"""
Strongly typed state for the LangGraph voice-note-to-song workflow.
Uses TypedDict with total=False so nodes can return partial updates.
"""

from typing import Optional, TypedDict


class SongGenerationState(TypedDict, total=False):
    """
    State passed between workflow nodes.
    All fields are optional to allow incremental updates per node.
    """

    # --- Core state (required for pipeline flow) ---
    audio_file: Optional[str]      # Path to uploaded voice note
    transcript: Optional[str]      # Output of transcription_agent
    lyrics: Optional[str]         # Output of lyrics_agent
    instrumental: Optional[str]   # Path to instrumental track (suno_music_agent)
    final_song: Optional[str]     # Path to mixed final MP3 (mixing_agent)
    cover_art: Optional[str]      # Path to cover art PNG (cover_art_agent)

    # --- Pipeline metadata ---
    job_id: Optional[str]         # Unique job identifier
    genre: Optional[str]          # Music genre (used by lyrics + suno)
    mood: Optional[str]           # Mood (used by lyrics + suno)

    # --- Error handling ---
    error: Optional[str]          # Set when a step fails
    step: Optional[str]           # Name of the step that failed

    # --- BGM info (set by mixing_agent) ---
    has_bgm: Optional[bool]       # True if real instrumental was mixed, False if placeholder/vocal-only
