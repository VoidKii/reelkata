"""Burn styled captions into a video with FFmpeg's libass subtitles filter."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .captions import Cue, to_ass


def burn(video: str, cues: list[Cue], out_path: str, style: str = "reel") -> None:
    with tempfile.TemporaryDirectory() as tmp:
        ass = Path(tmp) / "captions.ass"
        ass.write_text(to_ass(cues, style=style), encoding="utf-8")
        # Escape path for the ffmpeg filter parser (Windows drive colons etc.)
        ass_filter_path = str(ass).replace("\\", "/").replace(":", r"\:")
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", video,
             "-vf", f"subtitles='{ass_filter_path}'",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-c:a", "copy", out_path],
            check=True)
