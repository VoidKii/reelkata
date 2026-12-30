# Contributing to ReelKata

Thanks for helping creators caption in their own language!

## Quick start
```bash
git clone https://github.com/VoidKii/reelkata
cd reelkata
pip install -e .
python -m unittest discover -s tests -v
```

## Most wanted contributions
- Caption samples (SRT/VTT) in Nepali, Hindi, Urdu, Bengali, Tamil, etc. that wrap or render wrong — open an issue with the file.
- New ASS caption styles (add to `ASS_STYLES` in `src/reelkata/captions.py`).
- Windows/macOS install fixes and docs.
- Karaoke word-timing, batch mode, GUI — see the roadmap in README.

## Rules
- No paid APIs, no telemetry, no uploading user media. Local-first is the point.
- Keep the core dependency-free (standard library + FFmpeg). Heavy deps go in optional extras.
- Add a test for every fix.
