"""Optional local transcription via faster-whisper (free, offline, no API key).

Install with:  pip install "reelkata[transcribe]"
Hindi/Nepali work well with the `small` model or larger.
"""
from __future__ import annotations

from .captions import Cue


def transcribe(path: str, model_size: str = "small", language: str | None = None) -> list[Cue]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SystemExit(
            "Transcription needs the optional extra:\n"
            '  pip install "reelkata[transcribe]"\n'
            "Everything else in ReelKata works without it."
        ) from exc
    model = WhisperModel(model_size, device="auto", compute_type="auto")
    segments, _info = model.transcribe(path, language=language, vad_filter=True)
    return [Cue(s.start, s.end, s.text.strip()) for s in segments if s.text.strip()]
