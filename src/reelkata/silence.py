"""Silence detection and cutting via FFmpeg (no paid APIs, fully local)."""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass


@dataclass
class Segment:
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


def probe_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", path],
        capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


def detect_silences(path: str, noise_db: float = -35.0, min_silence: float = 0.6) -> list[Segment]:
    """Return silent ranges using ffmpeg's silencedetect filter."""
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path,
         "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
         "-f", "null", "-"],
        capture_output=True, text=True)
    silences, start = [], None
    for line in proc.stderr.splitlines():
        m = re.search(r"silence_start:\s*([\d.]+)", line)
        if m:
            start = float(m.group(1))
        m = re.search(r"silence_end:\s*([\d.]+)", line)
        if m and start is not None:
            silences.append(Segment(start, float(m.group(1))))
            start = None
    if start is not None:  # silence running to EOF
        silences.append(Segment(start, probe_duration(path)))
    return silences


def keep_segments(duration: float, silences: list[Segment],
                  pad: float = 0.12, min_keep: float = 0.25) -> list[Segment]:
    """Invert silences into speech segments, keeping a little breathing room."""
    keeps, cursor = [], 0.0
    for s in silences:
        seg = Segment(cursor, min(duration, s.start + pad))
        if seg.duration >= min_keep:
            keeps.append(seg)
        cursor = max(cursor, s.end - pad)
    tail = Segment(cursor, duration)
    if tail.duration >= min_keep:
        keeps.append(tail)
    # merge overlaps created by padding
    merged: list[Segment] = []
    for seg in keeps:
        if merged and seg.start <= merged[-1].end:
            merged[-1] = Segment(merged[-1].start, max(merged[-1].end, seg.end))
        else:
            merged.append(seg)
    return merged


def plan(path: str, noise_db: float = -35.0, min_silence: float = 0.6,
         pad: float = 0.12) -> dict:
    duration = probe_duration(path)
    silences = detect_silences(path, noise_db, min_silence)
    keeps = keep_segments(duration, silences, pad)
    kept = sum(s.duration for s in keeps)
    return {
        "input": path,
        "duration": round(duration, 3),
        "kept_duration": round(kept, 3),
        "removed_seconds": round(duration - kept, 3),
        "segments": [{"start": round(s.start, 3), "end": round(s.end, 3)} for s in keeps],
    }


def cut(path: str, out_path: str, segments: list[Segment]) -> None:
    """Cut + concat the kept segments, re-encoding for frame accuracy."""
    if not segments:
        raise ValueError("no speech segments found — try a lower --noise-db")
    parts, labels = [], []
    for i, s in enumerate(segments):
        parts.append(
            f"[0:v]trim=start={s.start}:end={s.end},setpts=PTS-STARTPTS[v{i}];"
            f"[0:a]atrim=start={s.start}:end={s.end},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    graph = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(segments)}:v=1:a=1[v][a]"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", path,
         "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-c:a", "aac", "-b:a", "192k", out_path],
        check=True)
