import { useRef, useEffect } from 'react';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function SongPlayer({ jobId, finalSongUrl }) {
  const audioRef = useRef(null);
  const src = finalSongUrl
    ? `${API_BASE}${finalSongUrl.startsWith('/') ? '' : '/'}${finalSongUrl}`
    : (jobId ? `${API_BASE}/song/${jobId}/final_song` : null);

  useEffect(() => {
    if (audioRef.current && src) {
      audioRef.current.load();
    }
  }, [src]);

  if (!src) return null;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold text-slate-800">Generated song</h2>
      <audio
        ref={audioRef}
        controls
        className="w-full"
        src={src}
        preload="metadata"
      >
        Your browser does not support the audio element.
      </audio>
      <a
        href={src}
        download="final_song.mp3"
        className="mt-3 inline-block text-sm font-medium text-indigo-600 hover:text-indigo-700"
      >
        Download MP3
      </a>
    </div>
  );
}
