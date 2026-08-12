# Voice Note → AI Song Generator

Full-stack application that converts a user's voice note into an AI-generated song: transcription → lyrics → music → mixing → optional cover art.

## Tech stack

- **Backend:** Python 3.11, FastAPI, LangGraph, LangChain, OpenAI (Whisper + GPT + DALL·E), Suno AI API, FFmpeg
- **Frontend:** Next.js, React, Tailwind CSS
- **Environment:** Python 3.11+, Node.js 18+

## Project structure

```
ai-song-generator/
├── backend/
│   ├── main.py              # FastAPI app
│   ├── config.py            # Env and paths
│   ├── graph.py             # LangGraph workflow
│   ├── agents/
│   │   ├── upload_node.py
│   │   ├── transcription_agent.py
│   │   ├── lyrics_agent.py
│   │   ├── suno_music_agent.py
│   │   ├── mixing_agent.py
│   │   └── cover_art_agent.py
│   ├── services/
│   │   ├── openai_service.py
│   │   ├── suno_service.py
│   │   └── audio_service.py
│   ├── utils/
│   └── models/
├── frontend/                 # Next.js app
├── data/
│   ├── uploads/
│   ├── processed/
│   └── outputs/
├── scripts/
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

### 1. Backend (Python)

```bash
cd ai-song-generator
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
```

Copy environment variables:

```bash
cp .env.example .env
```

Edit `.env` and set:

- `OPENAI_API_KEY` — required for transcription, lyrics, and cover art (Whisper, GPT, DALL·E).
- `SUNO_API_KEY` — optional; if missing, a placeholder instrumental is used so the pipeline still runs.
- `SUNO_API_BASE_URL` — use `https://api.sunoapi.org` for BGM. **Do not use** `https://api.suno.ai` (it often returns 503 and no BGM will be added).

Install **FFmpeg** and ensure it is on your PATH (required for mixing):

- macOS: `brew install ffmpeg`
- Ubuntu: `sudo apt install ffmpeg`
- Windows: [FFmpeg downloads](https://ffmpeg.org/download.html)

Run the backend from the **project root** so that `data/` and `backend/` are correct:

```bash
# From ai-song-generator/
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Or from project root:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

If you run from `backend/`, ensure your working directory is `backend` (so `config` and paths resolve). The app creates `data/uploads`, `data/processed`, `data/outputs` relative to `config.PROJECT_ROOT` (parent of `backend/`).

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

To point the frontend at another API URL:

```bash
# .env.local in frontend/
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## API

- **POST /upload** — Upload a voice note (`.wav` or `.mp3`). Returns `job_id`.
- **POST /generate-song** — Body: `{ "job_id": "<id>", "genre": "pop", "mood": "uplifting" }`. Runs the full pipeline; returns status and URLs for song, lyrics, cover art.
- **GET /song/{job_id}** — Get status and output URLs for a job.
- **GET /song/{job_id}/final_song** — Download final mixed MP3.
- **GET /song/{job_id}/lyrics** — Download `lyrics.txt`.
- **GET /song/{job_id}/cover_art** — Download cover art PNG.
- **GET /health** — Health check.

## Workflow (LangGraph)

1. **Upload** — Validate `audio_file` and `job_id`.
2. **Transcription** — OpenAI Whisper: voice → transcript.
3. **Lyrics** — OpenAI GPT: transcript → structured lyrics (Verse, Chorus, Bridge).
4. **Music** — Suno API: lyrics + genre + mood → instrumental (or placeholder if no Suno key).
5. **Mixing** — FFmpeg: mix vocals + instrumental, normalize, export MP3.
6. **Cover art** — OpenAI DALL·E: theme from lyrics → album cover PNG.
7. **Output** — Write `lyrics.txt`; state contains paths to `final_song.mp3` and `cover_art.png`.

## Outputs

For each job, under `data/outputs/<job_id>/`:

- `final_song.mp3` — Mixed song
- `lyrics.txt` — Generated lyrics
- `cover_art.png` — Generated cover art

## Reproducibility

- Use a fixed Python 3.11+ and Node 18+.
- Set API keys in `.env` (no secrets in code).
- Run backend from `backend/` (or project root with `uvicorn backend.main:app`).
- FFmpeg must be installed for mixing; without Suno key, instrumental is a short silent WAV so the rest of the pipeline still runs.
