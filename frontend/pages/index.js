import { useState, useCallback } from 'react';
import axios from 'axios';
import UploadAudio from '../components/UploadAudio';
import SongPlayer from '../components/SongPlayer';
import LyricsDisplay from '../components/LyricsDisplay';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function Home() {
  const [jobId, setJobId] = useState(null);
  const [genre, setGenre] = useState('pop');
  const [mood, setMood] = useState('uplifting');
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const onUploadSuccess = useCallback((id) => {
    setJobId(id);
    setResult(null);
    setError(null);
  }, []);

  const handleGenerate = useCallback(async () => {
    if (!jobId || generating) return;
    setGenerating(true);
    setError(null);
    setResult(null);
    try {
      const { data } = await axios.post(`${API_BASE}/generate-song`, {
        job_id: jobId,
        genre,
        mood,
      });
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Generation failed');
    } finally {
      setGenerating(false);
    }
  }, [jobId, genre, mood, generating]);

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-slate-100">
      <div className="mx-auto max-w-2xl px-4 py-12 sm:px-6 lg:px-8">
        <header className="mb-10 text-center">
          <h1 className="text-3xl font-bold text-slate-900 sm:text-4xl">
            Voice Note → AI Song
          </h1>
          <p className="mt-2 text-slate-600">
            Upload a voice note and get an AI-generated song with lyrics and cover art.
          </p>
        </header>

        <div className="space-y-6">
          <UploadAudio onUploadSuccess={onUploadSuccess} />

          {jobId && (
            <>
              <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="mb-4 text-lg font-semibold text-slate-800">2. Options & generate</h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700">Genre</label>
                    <input
                      type="text"
                      value={genre}
                      onChange={(e) => setGenre(e.target.value)}
                      placeholder="e.g. pop, rock"
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-800 shadow-sm focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700">Mood</label>
                    <input
                      type="text"
                      value={mood}
                      onChange={(e) => setMood(e.target.value)}
                      placeholder="e.g. uplifting, calm"
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-800 shadow-sm focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                    />
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleGenerate}
                  disabled={generating}
                  className="mt-4 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {generating ? 'Generating song…' : 'Generate song'}
                </button>
                <p className="mt-2 text-xs text-slate-500">Job ID: {jobId}</p>
              </div>

              {error && (
                <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                  {error}
                </div>
              )}

              {result && (
                <>
                  {result.status === 'failed' && result.error && (
                    <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                      {result.error}
                    </div>
                  )}
                  {result.cover_art_url && (
                    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                      <h2 className="mb-4 text-lg font-semibold text-slate-800">Cover art</h2>
                      <img
                        src={`${API_BASE}${result.cover_art_url.startsWith('/') ? '' : '/'}${result.cover_art_url}`}
                        alt="Cover art"
                        className="h-48 w-48 rounded-lg object-cover sm:h-64 sm:w-64"
                      />
                    </div>
                  )}
                  <SongPlayer jobId={jobId} finalSongUrl={result.final_song_url} />
                  <LyricsDisplay
                    lyrics={result.lyrics}
                    jobId={jobId}
                    lyricsUrl={result.lyrics_url}
                  />
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
