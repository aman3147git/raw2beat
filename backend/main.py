"""
FastAPI application: Voice Note → AI Song Generator.
Endpoints: POST /upload, POST /generate-song, GET /song/{id}
"""

import asyncio
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from config import UPLOADS_DIR, OUTPUTS_DIR, ALLOWED_AUDIO_EXTENSIONS, MAX_UPLOAD_SIZE_MB
from graph import get_graph
from utils.file_utils import generate_job_id, get_upload_path, get_output_path
from utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="Voice Note → AI Song Generator",
    description="Convert voice notes to AI-generated songs",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UploadResponse(BaseModel):
    """Response after uploading a voice note."""

    job_id: str
    message: str


class GenerateSongRequest(BaseModel):
    """Request body for starting song generation."""

    job_id: str
    genre: Optional[str] = "pop"
    mood: Optional[str] = "uplifting"


class SongStatusResponse(BaseModel):
    """Response for song status and outputs."""

    job_id: str
    status: str
    error: Optional[str] = None
    transcript: Optional[str] = None
    lyrics: Optional[str] = None
    final_song_url: Optional[str] = None
    lyrics_url: Optional[str] = None
    cover_art_url: Optional[str] = None
    has_bgm: Optional[bool] = None  # True if real instrumental was mixed, False if vocal-only (Suno failed)
    message: Optional[str] = None   # e.g. "No BGM: Suno API failed. Check backend logs for details."


def _check_extension(filename: str) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {list(ALLOWED_AUDIO_EXTENSIONS)}",
        )


@app.post("/upload", response_model=UploadResponse)
async def upload_voice_note(file: UploadFile = File(...)) -> UploadResponse:
    """
    Upload a voice note (.wav or .mp3). Returns a job_id to use with POST /generate-song.
    """
    _check_extension(file.filename or "")
    job_id = generate_job_id()
    save_path = get_upload_path(job_id, file.filename or "audio.wav")
    try:
        content = await file.read()
        if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Max size: {MAX_UPLOAD_SIZE_MB} MB",
            )
        save_path.write_bytes(content)
    except Exception as e:
        logger.exception("Upload failed: %s", e)
        raise HTTPException(status_code=500, detail="Upload failed") from e
    logger.info("Uploaded file for job_id=%s to %s", job_id, save_path)
    return UploadResponse(job_id=job_id, message="Upload successful. Call POST /generate-song with this job_id.")


@app.post("/generate-song", response_model=SongStatusResponse)
async def generate_song(req: GenerateSongRequest) -> SongStatusResponse:
    """
    Run the full pipeline for the given job_id (from POST /upload).
    Returns status and URLs to final_song, lyrics, and cover_art when ready.
    """
    job_id = req.job_id
    upload_path = get_upload_path(job_id, f"{job_id}.wav")
    # Resolve actual path: we saved as {job_id}{ext}, so look for any existing upload with this job_id
    upload_candidate = None
    for ext in ALLOWED_AUDIO_EXTENSIONS:
        p = UPLOADS_DIR / f"{job_id}{ext}"
        if p.exists():
            upload_candidate = p
            break
    if not upload_candidate or not upload_candidate.exists():
        raise HTTPException(status_code=404, detail="Job not found. Upload a file first with POST /upload.")

    graph = get_graph()
    initial_state = {
        "audio_file": str(upload_candidate),
        "job_id": job_id,
        "genre": req.genre or "pop",
        "mood": req.mood or "uplifting",
    }
    try:
        # Run graph (async); LangGraph's invoke_async or similar
        config = {"configurable": {"thread_id": job_id}}
        final_state = await graph.ainvoke(initial_state, config=config)
    except Exception as e:
        logger.exception("Pipeline failed: %s", e)
        return SongStatusResponse(
            job_id=job_id,
            status="failed",
            error=str(e),
        )

    error = final_state.get("error")
    status = "failed" if error else "completed"
    base = f"/song/{job_id}"
    has_bgm = final_state.get("has_bgm")
    message = None
    if has_bgm is False and not error:
        message = "No BGM was added (Suno API failed or unavailable). Check backend logs for the exact error."
    return SongStatusResponse(
        job_id=job_id,
        status=status,
        error=error,
        transcript=final_state.get("transcript"),
        lyrics=final_state.get("lyrics"),
        final_song_url=f"{base}/final_song" if final_state.get("final_song") else None,
        lyrics_url=f"{base}/lyrics" if final_state.get("lyrics") else None,
        cover_art_url=f"{base}/cover_art" if final_state.get("cover_art") else None,
        has_bgm=has_bgm,
        message=message,
    )


@app.get("/song/{job_id}")
async def get_song_info(job_id: str) -> SongStatusResponse:
    """
    Get status and metadata for a song job. Does not re-run the pipeline.
    """
    # Check if we have outputs for this job
    out_dir = OUTPUTS_DIR / job_id
    final_song = out_dir / "final_song.mp3"
    lyrics_file = out_dir / "lyrics.txt"
    cover_art = out_dir / "cover_art.png"
    base = f"/song/{job_id}"
    return SongStatusResponse(
        job_id=job_id,
        status="completed" if final_song.exists() else "unknown",
        final_song_url=f"{base}/final_song" if final_song.exists() else None,
        lyrics_url=f"{base}/lyrics" if lyrics_file.exists() else None,
        cover_art_url=f"{base}/cover_art" if cover_art.exists() else None,
    )


@app.get("/song/{job_id}/final_song")
async def download_final_song(job_id: str):
    """Stream or download the final mixed song MP3."""
    path = get_output_path(job_id, "final_song.mp3")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Final song not found")
    return FileResponse(path, media_type="audio/mpeg", filename="final_song.mp3")


@app.get("/song/{job_id}/lyrics")
async def download_lyrics(job_id: str):
    """Download lyrics.txt."""
    path = get_output_path(job_id, "lyrics.txt")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Lyrics not found")
    return FileResponse(path, media_type="text/plain", filename="lyrics.txt")


@app.get("/song/{job_id}/cover_art")
async def download_cover_art(job_id: str):
    """Download cover art PNG."""
    path = get_output_path(job_id, "cover_art.png")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Cover art not found")
    return FileResponse(path, media_type="image/png", filename="cover_art.png")


@app.get("/health")
async def health():
    """Health check."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
