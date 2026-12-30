"""ReelKata command line: captions, silence cutting, burn-in, transcribe."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__
from .captions import ASS_STYLES, parse_captions, reflow, shift, to_ass, to_srt, to_vtt
from .silence import Segment, cut, plan


def _read_cues(path: str):
    return parse_captions(Path(path).read_text(encoding="utf-8-sig"), path)


def _write_cues(cues, out: str, style: str = "reel") -> None:
    ext = Path(out).suffix.lower()
    if ext == ".vtt":
        text = to_vtt(cues)
    elif ext == ".ass":
        text = to_ass(cues, style=style)
    else:
        text = to_srt(cues)
    Path(out).write_text(text, encoding="utf-8")
    print(f"wrote {len(cues)} cues -> {out}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="reelkata",
                                description="Free local Reel captions + silence cutter. No paid APIs.")
    p.add_argument("--version", action="version", version=f"reelkata {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("captions", help="reflow/convert SRT/VTT into punchy Reel captions")
    c.add_argument("input")
    c.add_argument("-o", "--output", required=True)
    c.add_argument("--max-chars", type=int, default=22, help="chars per line (default 22)")
    c.add_argument("--max-lines", type=int, default=2)
    c.add_argument("--style", choices=sorted(ASS_STYLES), default="reel", help="ASS style")
    c.add_argument("--shift", type=float, default=0.0, help="shift all cues by N seconds")
    c.add_argument("--no-reflow", action="store_true", help="convert only, keep cue timing")

    s = sub.add_parser("silence", help="detect and cut silence from a video")
    s.add_argument("input")
    s.add_argument("-o", "--output", help="output video (omit for plan-only JSON)")
    s.add_argument("--noise-db", type=float, default=-35.0)
    s.add_argument("--min-silence", type=float, default=0.6, help="seconds")
    s.add_argument("--pad", type=float, default=0.12, help="breathing room kept, seconds")

    b = sub.add_parser("burn", help="burn styled captions into a video")
    b.add_argument("video")
    b.add_argument("captions")
    b.add_argument("-o", "--output", required=True)
    b.add_argument("--style", choices=sorted(ASS_STYLES), default="reel")
    b.add_argument("--no-reflow", action="store_true")

    t = sub.add_parser("transcribe", help="local speech-to-text (optional faster-whisper)")
    t.add_argument("input")
    t.add_argument("-o", "--output", required=True)
    t.add_argument("--model", default="small")
    t.add_argument("--language", default=None, help="e.g. hi, ne, en (default: auto)")

    sub.add_parser("doctor", help="check ffmpeg and optional extras")

    args = p.parse_args(argv)

    if args.cmd == "doctor":
        for tool in ("ffmpeg", "ffprobe"):
            print(f"{tool}: {shutil.which(tool) or 'NOT FOUND — install FFmpeg'}")
        try:
            import faster_whisper  # noqa: F401
            print("faster-whisper: installed (transcribe available)")
        except ImportError:
            print('faster-whisper: not installed (optional; pip install "reelkata[transcribe]")')
        return 0

    if args.cmd == "captions":
        cues = _read_cues(args.input)
        if not args.no_reflow:
            cues = reflow(cues, max_chars=args.max_chars, max_lines=args.max_lines,
                          max_cue_chars=args.max_chars * args.max_lines)
        if args.shift:
            cues = shift(cues, args.shift)
        _write_cues(cues, args.output, style=args.style)
        return 0

    if args.cmd == "silence":
        result = plan(args.input, args.noise_db, args.min_silence, args.pad)
        print(json.dumps(result, indent=2))
        if args.output:
            segments = [Segment(s["start"], s["end"]) for s in result["segments"]]
            cut(args.input, args.output, segments)
            print(f"cut {result['removed_seconds']}s of silence -> {args.output}")
        return 0

    if args.cmd == "burn":
        from .burn import burn
        cues = _read_cues(args.captions)
        if not args.no_reflow:
            cues = reflow(cues)
        burn(args.video, cues, args.output, style=args.style)
        print(f"burned {len(cues)} cues -> {args.output}")
        return 0

    if args.cmd == "transcribe":
        from .transcribe import transcribe
        cues = reflow(transcribe(args.input, args.model, args.language))
        _write_cues(cues, args.output)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
