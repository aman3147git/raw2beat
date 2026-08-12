const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function LyricsDisplay({ lyrics, jobId, lyricsUrl }) {
  const downloadUrl = lyricsUrl
    ? `${API_BASE}${lyricsUrl.startsWith('/') ? '' : '/'}${lyricsUrl}`
    : (jobId ? `${API_BASE}/song/${jobId}/lyrics` : null);

  if (!lyrics && !downloadUrl) return null;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold text-slate-800">Lyrics</h2>
      <pre className="whitespace-pre-wrap rounded-lg bg-slate-50 p-4 text-sm text-slate-700 font-sans">
        {lyrics || 'Loading…'}
      </pre>
      {downloadUrl && (
        <a
          href={downloadUrl}
          download="lyrics.txt"
          className="mt-3 inline-block text-sm font-medium text-indigo-600 hover:text-indigo-700"
        >
          Download lyrics.txt
        </a>
      )}
    </div>
  );
}
