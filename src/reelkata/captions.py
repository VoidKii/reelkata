"""Caption parsing, Reel-friendly reflow, and ASS/SRT/VTT writing.

Pure standard library. Devanagari-aware: wrapping never splits a base
character from its combining marks (matras, virama, nukta, ZWJ/ZWNJ),
so Nepali/Hindi words stay intact on screen.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass
class Cue:
    start: float  # seconds
    end: float
    text: str


# ---------------------------------------------------------------- time utils
def parse_timestamp(ts: str) -> float:
    ts = ts.strip().replace(".", ",")
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000


def fmt_srt(t: float) -> str:
    t = max(0.0, t)
    ms = round((t - int(t)) * 1000)
    if ms == 1000:
        t, ms = int(t) + 1, 0
    t = int(t)
    return f"{t // 3600:02d}:{(t % 3600) // 60:02d}:{t % 60:02d},{ms:03d}"


def fmt_vtt(t: float) -> str:
    return fmt_srt(t).replace(",", ".")


def fmt_ass(t: float) -> str:
    t = max(0.0, t)
    cs = round((t - int(t)) * 100)
    if cs == 100:
        t, cs = int(t) + 1, 0
    t = int(t)
    return f"{t // 3600}:{(t % 3600) // 60:02d}:{t % 60:02d}.{cs:02d}"


# ------------------------------------------------------------------- parsing
_SRT_BLOCK = re.compile(
    r"(?:\d+\s*\n)?(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})[^\n]*\n(.*?)(?=\n\s*\n|\Z)",
    re.S,
)


def parse_srt(text: str) -> list[Cue]:
    cues = []
    for m in _SRT_BLOCK.finditer(text.replace("\r\n", "\n")):
        body = " ".join(line.strip() for line in m.group(3).splitlines() if line.strip())
        body = re.sub(r"<[^>]+>", "", body).strip()
        if body:
            cues.append(Cue(parse_timestamp(m.group(1)), parse_timestamp(m.group(2)), body))
    return cues


def parse_vtt(text: str) -> list[Cue]:
    text = re.sub(r"^WEBVTT[^\n]*\n", "", text.replace("\r\n", "\n"))
    return parse_srt(text)


def parse_captions(text: str, filename: str = "") -> list[Cue]:
    if filename.lower().endswith(".vtt") or text.lstrip().startswith("WEBVTT"):
        return parse_vtt(text)
    return parse_srt(text)


# ------------------------------------------------------------------- writing
def to_srt(cues: list[Cue]) -> str:
    out = []
    for i, c in enumerate(cues, 1):
        out.append(f"{i}\n{fmt_srt(c.start)} --> {fmt_srt(c.end)}\n{c.text}\n")
    return "\n".join(out)


def to_vtt(cues: list[Cue]) -> str:
    out = ["WEBVTT\n"]
    for c in cues:
        out.append(f"{fmt_vtt(c.start)} --> {fmt_vtt(c.end)}\n{c.text}\n")
    return "\n".join(out)


ASS_STYLES = {
    # name: (font, size, primary, outline_colour, bold, outline, alignment, margin_v)
    "reel": ("Arial", 54, "&H00FFFFFF", "&H00000000", -1, 4, 2, 90),
    "reel-yellow": ("Arial", 56, "&H0000FFFF", "&H00000000", -1, 4, 2, 90),
    "center": ("Arial", 60, "&H00FFFFFF", "&H00000000", -1, 5, 5, 0),
    "minimal": ("Arial", 40, "&H00FFFFFF", "&H80000000", 0, 2, 2, 60),
}


def to_ass(cues: list[Cue], style: str = "reel", width: int = 1080, height: int = 1920) -> str:
    font, size, primary, outline_c, bold, outline, align, margin_v = ASS_STYLES[style]
    header = f"""[Script Info]
Title: ReelKata captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},{primary},&H000000FF,{outline_c},&H64000000,{bold},0,0,0,100,100,0,0,1,{outline},1,{align},40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for c in cues:
        text = c.text.replace("\n", r"\N")
        lines.append(f"Dialogue: 0,{fmt_ass(c.start)},{fmt_ass(c.end)},Default,,0,0,0,,{text}")
    return header + "\n".join(lines) + "\n"


# ------------------------------------------------------- Devanagari-safe wrap
_JOINERS = {"\u200c", "\u200d", "\u094d"}  # ZWNJ, ZWJ, virama


def graphemes(s: str) -> list[str]:
    """Split into user-perceived characters (base + combining marks)."""
    out: list[str] = []
    for ch in s:
        if out and (unicodedata.combining(ch)
                    or unicodedata.category(ch) in ("Mn", "Mc", "Me")
                    or ch in _JOINERS or out[-1][-1] in _JOINERS):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def display_len(s: str) -> int:
    return len(graphemes(s))


def wrap_text(text: str, max_chars: int = 22, max_lines: int = 2) -> str:
    """Word-wrap for vertical video; long words are hard-split grapheme-safely."""
    words, lines, cur = text.split(), [], ""
    for word in words:
        while display_len(word) > max_chars:  # hard-split overlong word
            g = graphemes(word)
            head, word = "".join(g[:max_chars]), "".join(g[max_chars:])
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(head)
        cand = f"{cur} {word}".strip()
        if display_len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return "\n".join(lines[:max_lines]) if len(lines) <= max_lines else "\n".join(lines)


def reflow(cues: list[Cue], max_chars: int = 22, max_lines: int = 2,
           max_cue_chars: int = 44, min_dur: float = 0.8) -> list[Cue]:
    """Split long cues into short, punchy Reel captions with proportional timing."""
    out: list[Cue] = []
    for cue in cues:
        words = cue.text.split()
        chunks: list[str] = []
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip()
            fits = (display_len(cand) <= max_cue_chars
                    and len(wrap_text(cand, max_chars, max_lines).splitlines()) <= max_lines)
            if fits or not cur:
                cur = cand
            else:
                chunks.append(cur)
                cur = w
        if cur:
            chunks.append(cur)
        total = sum(display_len(c) for c in chunks) or 1
        span = max(cue.end - cue.start, min_dur * len(chunks))
        t = cue.start
        for i, chunk in enumerate(chunks):
            dur = span * display_len(chunk) / total
            end = cue.start + span if i == len(chunks) - 1 else t + dur
            out.append(Cue(round(t, 3), round(end, 3), wrap_text(chunk, max_chars, max_lines)))
            t = end
    return out


def shift(cues: list[Cue], offset: float) -> list[Cue]:
    return [Cue(max(0.0, c.start + offset), max(0.0, c.end + offset), c.text) for c in cues]
