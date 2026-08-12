"""
Robust audio processing pipeline using FFmpeg via subprocess.

All outputs are saved under:
- data/processed/ for intermediate files (normalized, converted, mixed)
- data/outputs/ for the final exported MP3

Provides: normalize_audio, convert_to_wav, mix_tracks, export_final_song.
"""

import subprocess
import uuid
from pathlib import Path

from config import PROCESSED_DIR, OUTPUTS_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

FFMPEG_CMD = "ffmpeg"
DEFAULT_NORMALIZE_TARGET_LUFS = -14.0
# Mix balance: vocal more prominent, BGM slightly behind
VOCAL_VOLUME = 1.2
INSTRUMENTAL_VOLUME = 0.55
MP3_QUALITY = "2"  # 0–9, lower = better

# When instrumental is smaller than this (bytes), treat as placeholder (silent) and use vocal+reverb instead of mix
PLACEHOLDER_INSTRUMENTAL_MAX_BYTES = 300_000  # ~2–3 sec silent WAV

# Vocal production: compression and EQ so voice sits well in mix or stands alone
VOCAL_HIGHPASS_HZ = 80
VOCAL_PRESENCE_DB = 1.5
VOCAL_COMPRESS_THRESHOLD_DB = -18
VOCAL_COMPRESS_RATIO = 3.0
# Lofi-style vocal: soften highs, add warmth (lowpass + gentle bass)
VOCAL_LOWPASS_HZ = 11000   # roll off very bright highs for lofi feel
VOCAL_WARMTH_DB = 1.0      # slight low-mid boost (e.g. 200–300 Hz)


def _ensure_file_exists(path: str, label: str = "File") -> Path:
    """Validate that path exists and is a file; return Path. Raise ValueError otherwise."""
    p = Path(path).resolve()
    if not p.exists():
        raise FileNotFoundError(f"{label} does not exist: {path}")
    if not p.is_file():
        raise ValueError(f"{label} is not a file: {path}")
    return p


def _run_ffmpeg(args: list[str], description: str) -> None:
    """
    Run FFmpeg with the given args. Raise RuntimeError on non-zero exit or if FFmpeg not found.
    """
    cmd = [FFMPEG_CMD, "-y", "-hide_banner", "-loglevel", "error", "-stats"] + args
    logger.debug("FFmpeg: %s", " ".join(cmd))
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,
        )
    except FileNotFoundError:
        logger.error("FFmpeg not found. Install FFmpeg and add it to PATH.")
        raise RuntimeError(
            "FFmpeg is required for audio processing. Please install FFmpeg and add it to PATH."
        ) from None
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg timed out: %s", description)
        raise RuntimeError(f"FFmpeg timed out while {description}") from None

    if result.returncode != 0:
        err = (result.stderr or result.stdout or "Unknown error").strip()
        logger.error("FFmpeg failed (%s): %s", description, err)
        raise RuntimeError(f"FFmpeg {description}: {err}")


def normalize_audio(input_path: str) -> str:
    """
    Normalize volume of an audio file using FFmpeg (loudnorm filter).
    Output is saved in data/processed/ with a unique name.

    Args:
        input_path: Path to the input audio file.

    Returns:
        Path to the normalized audio file (WAV) in data/processed/.

    Raises:
        FileNotFoundError: If input_path does not exist.
        ValueError: If input_path is not a file.
        RuntimeError: If FFmpeg fails or is not available.
    """
    logger.info("normalize_audio started | input=%s", input_path)
    inp = _ensure_file_exists(input_path, "Input audio")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{uuid.uuid4().hex}_normalized.wav"
    out_path = PROCESSED_DIR / out_name

    # Two-pass loudnorm for consistent normalization (optional second pass for better accuracy)
    # Single-pass for simplicity and speed
    args = [
        "-i", str(inp),
        "-af", f"loudnorm=I={DEFAULT_NORMALIZE_TARGET_LUFS}:TP=-1.5:LRA=11.0",
        "-ar", "44100",
        "-ac", "1",
        str(out_path),
    ]
    _run_ffmpeg(args, "normalizing audio")
    out_str = str(out_path.resolve())
    logger.info("normalize_audio completed | output=%s", out_str)
    return out_str


def produce_vocal(input_path: str) -> str:
    """
    Produce the vocal with a lofi-style tone: highpass, lowpass (soft highs),
    warmth boost, presence, compression, then normalize. Voice sits clear over BGM.
    Output is saved in data/processed/.
    """
    logger.info("produce_vocal started | input=%s (lofi-style)", input_path)
    inp = _ensure_file_exists(input_path, "Vocal input")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{uuid.uuid4().hex}_vocal_produced.wav"
    out_path = PROCESSED_DIR / out_name
    # Chain: highpass → lowpass (lofi rolloff) → warmth (200Hz) → presence (3k) → compressor → loudnorm
    af = (
        f"highpass=f={VOCAL_HIGHPASS_HZ},"
        f"lowpass=f={VOCAL_LOWPASS_HZ},"
        f"equalizer=f=200:t=o:w=1:g={VOCAL_WARMTH_DB},"
        f"equalizer=f=3000:t=o:w=1:g={VOCAL_PRESENCE_DB},"
        f"acompressor=threshold={VOCAL_COMPRESS_THRESHOLD_DB}dB:ratio={VOCAL_COMPRESS_RATIO}:attack=5:release=50,"
        f"loudnorm=I={DEFAULT_NORMALIZE_TARGET_LUFS}:TP=-1.5:LRA=11.0"
    )
    args = [
        "-i", str(inp),
        "-af", af,
        "-ar", "44100",
        "-ac", "1",
        str(out_path),
    ]
    _run_ffmpeg(args, "producing vocal (lofi-style EQ + compression)")
    out_str = str(out_path.resolve())
    logger.info("produce_vocal completed | output=%s", out_str)
    return out_str


def convert_to_wav(input_path: str) -> str:
    """
    Convert any supported audio format to WAV (44.1 kHz, mono).
    Output is saved in data/processed/.

    Args:
        input_path: Path to the uploaded/input audio file.

    Returns:
        Path to the converted WAV file in data/processed/.

    Raises:
        FileNotFoundError: If input_path does not exist.
        ValueError: If input_path is not a file.
        RuntimeError: If FFmpeg fails or is not available.
    """
    logger.info("convert_to_wav started | input=%s", input_path)
    inp = _ensure_file_exists(input_path, "Input audio")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{uuid.uuid4().hex}.wav"
    out_path = PROCESSED_DIR / out_name

    args = [
        "-i", str(inp),
        "-ar", "44100",
        "-ac", "1",
        "-acodec", "pcm_s16le",
        str(out_path),
    ]
    _run_ffmpeg(args, "converting to WAV")
    out_str = str(out_path.resolve())
    logger.info("convert_to_wav completed | output=%s", out_str)
    return out_str


def mix_tracks(vocal_path: str, instrumental_path: str) -> str:
    """
    Mix vocal and instrumental tracks using FFmpeg (amix + volume).
    Output is saved in data/processed/ as WAV.

    Args:
        vocal_path: Path to the vocal/voice track.
        instrumental_path: Path to the instrumental track.

    Returns:
        Path to the mixed audio file (WAV) in data/processed/.

    Raises:
        FileNotFoundError: If either input does not exist.
        ValueError: If either input is not a file.
        RuntimeError: If FFmpeg fails or is not available.
    """
    logger.info("mix_tracks started | vocal=%s instrumental=%s", vocal_path, instrumental_path)
    vocal = _ensure_file_exists(vocal_path, "Vocal track")
    instrumental = _ensure_file_exists(instrumental_path, "Instrumental track")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{uuid.uuid4().hex}_mixed.wav"
    out_path = PROCESSED_DIR / out_name

    # [0:a] vocal, [1:a] instrumental; mix then normalize and soft limit for a polished master
    filter_complex = (
        f"[0:a]volume={VOCAL_VOLUME}[v];"
        f"[1:a]volume={INSTRUMENTAL_VOLUME}[i];"
        "[v][i]amix=inputs=2:duration=first:dropout_transition=0[mix];"
        "[mix]dynaudnorm,alimiter=limit=1[out]"
    )
    args = [
        "-i", str(vocal),
        "-i", str(instrumental),
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-ar", "44100",
        "-ac", "1",
        str(out_path),
    ]
    _run_ffmpeg(args, "mixing tracks")
    out_str = str(out_path.resolve())
    logger.info("mix_tracks completed | output=%s", out_str)
    return out_str


def export_final_song(mixed_path: str, job_id: str | None = None) -> str:
    """
    Export the mixed audio to final MP3 under data/outputs/.
    If job_id is provided, writes to data/outputs/{job_id}/final_song.mp3.
    Otherwise writes to data/outputs/{uuid}_final_song.mp3.

    Args:
        mixed_path: Path to the mixed audio file (e.g. WAV from mix_tracks).
        job_id: Optional job ID; when set, output is outputs/{job_id}/final_song.mp3.

    Returns:
        Path to the exported MP3 in data/outputs/.

    Raises:
        FileNotFoundError: If mixed_path does not exist.
        ValueError: If mixed_path is not a file.
        RuntimeError: If FFmpeg fails or is not available.
    """
    logger.info("export_final_song started | mixed_path=%s job_id=%s", mixed_path, job_id)
    mixed = _ensure_file_exists(mixed_path, "Mixed audio")
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    if job_id:
        out_dir = OUTPUTS_DIR / job_id
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "final_song.mp3"
    else:
        out_path = OUTPUTS_DIR / f"{uuid.uuid4().hex}_final_song.mp3"

    args = [
        "-i", str(mixed),
        "-acodec", "libmp3lame",
        "-q:a", MP3_QUALITY,
        "-ar", "44100",
        str(out_path),
    ]
    _run_ffmpeg(args, "exporting final MP3")
    out_str = str(out_path.resolve())
    logger.info("export_final_song completed | output=%s", out_str)
    return out_str


def is_placeholder_instrumental(instrumental_path: str) -> bool:
    """
    Return True if the file is likely the silent placeholder (no real Suno instrumental).
    Used to apply vocal-only effect instead of mixing with silence.
    """
    p = Path(instrumental_path).resolve()
    if not p.exists() or not p.is_file():
        return False
    return p.stat().st_size < PLACEHOLDER_INSTRUMENTAL_MAX_BYTES


def export_vocal_with_effect(vocal_path: str, job_id: str | None = None) -> str:
    """
    Export vocal to final MP3 with a produced, studio-style chain: reverb, delay, and final level.
    Used when no real instrumental is available; makes the voice note sound like a finished track.
    """
    logger.info("export_vocal_with_effect started | vocal=%s (no real instrumental)", vocal_path)
    vocal = _ensure_file_exists(vocal_path, "Vocal audio")
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    if job_id:
        out_dir = OUTPUTS_DIR / job_id
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "final_song.mp3"
    else:
        out_path = OUTPUTS_DIR / f"{uuid.uuid4().hex}_final_song.mp3"
    # Studio-style chain: reverb (room) + short delay for width → light compression → loudnorm → limiter
    reverb_af = (
        "aecho=0.8:0.88:100:0.25,"
        "aecho=0.6:0.66:250:0.15,"
        "acompressor=threshold=-20dB:ratio=2:attack=10:release=100,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,"
        "alimiter=limit=0.95"
    )
    args = [
        "-i", str(vocal),
        "-af", reverb_af,
        "-ar", "44100",
        "-ac", "1",
        "-acodec", "libmp3lame",
        "-q:a", MP3_QUALITY,
        str(out_path),
    ]
    _run_ffmpeg(args, "exporting vocal with reverb (no instrumental)")
    out_str = str(out_path.resolve())
    logger.info("export_vocal_with_effect completed | output=%s", out_str)
    return out_str


# Legacy async wrapper for backward compatibility; mixing_agent can call sync functions via to_thread
async def mix_audio(
    vocal_path: Path,
    instrumental_path: Path,
    output_path: Path,
    vocal_volume: float = VOCAL_VOLUME,
    instrumental_volume: float = INSTRUMENTAL_VOLUME,
) -> str:
    """
    Convenience: convert to WAV if needed, mix, normalize, and export to the given output_path.
    Kept for backward compatibility with mixing_agent that passes output_path.
    """
    import asyncio
    v = str(vocal_path.resolve())
    i = str(instrumental_path.resolve())
    mixed = await asyncio.to_thread(mix_tracks, v, i)
    # Export to the requested output path by writing there
    out_path = Path(output_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() != ".mp3":
        out_path = out_path.with_suffix(".mp3")
    args = [
        "-i", mixed,
        "-acodec", "libmp3lame", "-q:a", MP3_QUALITY,
        "-ar", "44100",
        str(out_path),
    ]
    await asyncio.to_thread(_run_ffmpeg, args, "exporting final MP3")
    return str(out_path)
