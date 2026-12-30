# ReelKata 🎬✂️

**Free, local captions + silence cutting for Reels & Shorts. No paid APIs. No uploads. Works offline.**

Built by a creator in Pokhara, Nepal, for creators everywhere — especially Nepali/Hindi creators whose captions break in every other tool.

![ReelKata burned-in Hindi captions](docs/assets/demo-frame.png)

## Why ReelKata?

- **Devanagari-safe captions** — wrapping never splits a matra/virama from its letter, so कि, क्ष, पोखरा render correctly. Most caption tools count raw Unicode codepoints and break these.
- **Punchy Reel timing** — long subtitle cues are split into short 1–2 line captions with proportional timing, the style that actually gets watched.
- **Silence cutter** — detects dead air and cuts it, keeping natural breathing room. A 10s test clip became 4.4s.
- **100% local & free** — Python standard library + FFmpeg. Your videos never leave your computer. No API keys, no credits, no watermark.
- **Optional local transcription** — add faster-whisper for offline Hindi/Nepali/English speech-to-text.

## Install

Requirements: Python 3.10+ and [FFmpeg](https://ffmpeg.org/download.html) on your PATH.

```bash
pipx install reelkata          # or: pip install reelkata
reelkata doctor                # check ffmpeg + optional extras
```

From source:

```bash
git clone https://github.com/VoidKii/reelkata
cd reelkata && pip install -e .
```

## Usage

```bash
# 1) Turn a long SRT/VTT into punchy Reel captions (SRT, VTT or styled ASS out)
reelkata captions input.srt -o captions.ass --style reel-yellow

# 2) See where the silence is (JSON plan), then cut it
reelkata silence video.mp4
reelkata silence video.mp4 -o video-tight.mp4 --min-silence 0.6 --pad 0.12

# 3) Burn styled captions straight into the video
reelkata burn video.mp4 captions.srt -o final.mp4 --style reel

# 4) Optional: transcribe locally (Hindi / Nepali / English), fully offline
pip install "reelkata[transcribe]"
reelkata transcribe video.mp4 -o captions.srt --language hi
```

Caption styles: `reel` (bold white), `reel-yellow`, `center` (big middle text), `minimal`.

Try it with the included example:

```bash
reelkata burn examples/demo-input.mp4 examples/hindi-nepali.srt -o out.mp4 --style reel-yellow
```

## How it works

| Piece | Tech |
|---|---|
| Caption parse/reflow | Pure Python, grapheme-aware wrapping (combining marks, virama, ZWJ/ZWNJ) |
| Silence detection/cutting | FFmpeg `silencedetect` + trim/concat, frame-accurate re-encode |
| Burn-in | FFmpeg libass `subtitles` filter with generated ASS styles (1080×1920) |
| Transcription (optional) | faster-whisper, local model, VAD filter |

## Roadmap

- [ ] Word-by-word karaoke highlighting (ASS `\k` tags)
- [ ] Roman Nepali/Hindi → Devanagari transliteration helper
- [ ] Batch folder mode for daily posting
- [ ] GUI wrapper for non-technical creators
- [ ] DaVinci Resolve / CapCut caption export presets

## Contributing

Issues and PRs welcome — especially caption samples in Nepali, Hindi, Urdu, Bengali and other scripts that break. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — free for personal and commercial use. See [LICENSE](LICENSE).

---

Made with ❤️ in Pokhara, Nepal by [Sandip Chapagai](https://sandip-video-editing-portfolio.pages.dev). If ReelKata saves you editing time, a ⭐ helps other creators find it.
