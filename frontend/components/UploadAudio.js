import { useState, useCallback } from 'react';
import axios from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function UploadAudio({ onUploadSuccess }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);

  const handleFileChange = useCallback((e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      const ext = selected.name?.toLowerCase().slice(selected.name.lastIndexOf('.'));
      if (['.wav', '.mp3', '.m4a', '.webm'].includes(ext)) {
        setFile(selected);
        setError(null);
      } else {
        setFile(null);
        setError('Please choose a .wav or .mp3 file.');
      }
    }
  }, []);

  const handleUpload = useCallback(async () => {
    if (!file || uploading) return;
    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const { data } = await axios.post(`${API_BASE}/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      onUploadSuccess?.(data.job_id);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  }, [file, uploading, onUploadSuccess]);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold text-slate-800">1. Upload voice note</h2>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        <input
          type="file"
          accept=".wav,.mp3,.m4a,.webm"
          onChange={handleFileChange}
          className="block w-full text-sm text-slate-600 file:mr-4 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-4 file:py-2 file:text-sm file:font-medium file:text-indigo-700 hover:file:bg-indigo-100"
        />
        <button
          type="button"
          onClick={handleUpload}
          disabled={!file || uploading}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {uploading ? 'Uploading…' : 'Upload'}
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
      {file && !error && <p className="mt-2 text-sm text-slate-500">Selected: {file.name}</p>}
    </div>
  );
}
