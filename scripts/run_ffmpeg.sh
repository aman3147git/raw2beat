#!/usr/bin/env bash
# Example script to verify FFmpeg is available for audio mixing.
# The mixing agent uses FFmpeg; ensure it is installed and on PATH.

set -e
if command -v ffmpeg &> /dev/null; then
  echo "FFmpeg found: $(ffmpeg -version | head -n1)"
else
  echo "FFmpeg not found. Install it for audio mixing:"
  echo "  - macOS: brew install ffmpeg"
  echo "  - Ubuntu: sudo apt install ffmpeg"
  echo "  - Windows: https://ffmpeg.org/download.html"
  exit 1
fi
