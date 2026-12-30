import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reelkata.captions import (Cue, display_len, graphemes, parse_srt, reflow,
                               shift, to_ass, to_srt, to_vtt, wrap_text)
from reelkata.silence import Segment, keep_segments

SAMPLE = """1
00:00:00,000 --> 00:00:04,000
लैपटॉप नहीं है तो रील भी नहीं बनेगी क्या बहाना ख़त्म करो

2
00:00:04,200 --> 00:00:06,000
पोखराको लेकसाइडबाट भिडियो
"""


class Captions(unittest.TestCase):
    def test_parse_srt(self):
        cues = parse_srt(SAMPLE)
        self.assertEqual(len(cues), 2)
        self.assertAlmostEqual(cues[1].start, 4.2)

    def test_roundtrip(self):
        cues = parse_srt(SAMPLE)
        self.assertEqual(len(parse_srt(to_srt(cues))), 2)
        self.assertTrue(to_vtt(cues).startswith("WEBVTT"))

    def test_graphemes_keep_matras_attached(self):
        # कि = क + ि (combining) must count as one perceived character
        self.assertEqual(graphemes("कि"), ["कि"])
        self.assertEqual(display_len("पोखरा"), 3)

    def test_reflow_splits_long_cue_and_keeps_span(self):
        cues = reflow(parse_srt(SAMPLE), max_chars=22, max_lines=2, max_cue_chars=30)
        self.assertGreater(len(cues), 2)
        self.assertAlmostEqual(cues[0].start, 0.0)
        for c in cues:
            for line in c.text.splitlines():
                self.assertLessEqual(display_len(line), 22)

    def test_wrap_never_breaks_devanagari(self):
        wrapped = wrap_text("क्षत्रिय धर्मको रक्षा गर्नुहोस्", max_chars=8)
        self.assertNotIn("\u094d\n", wrapped)  # virama never stranded at line end

    def test_ass_styles(self):
        ass = to_ass([Cue(0, 2, "नमस्ते")], style="reel-yellow")
        self.assertIn("PlayResX: 1080", ass)
        self.assertIn("Dialogue: 0,0:00:00.00,0:00:02.00", ass)

    def test_shift(self):
        self.assertEqual(shift([Cue(1, 2, "x")], 0.5)[0].start, 1.5)
        self.assertEqual(shift([Cue(0.2, 1, "x")], -1)[0].start, 0.0)


class Silence(unittest.TestCase):
    def test_keep_segments_inverts_silence(self):
        keeps = keep_segments(10.0, [Segment(2.0, 4.0), Segment(7.0, 8.0)], pad=0.1)
        self.assertEqual(len(keeps), 3)
        self.assertAlmostEqual(keeps[0].end, 2.1)
        self.assertAlmostEqual(keeps[1].start, 3.9)
        self.assertAlmostEqual(keeps[-1].end, 10.0)

    def test_no_silence_keeps_everything(self):
        self.assertEqual(keep_segments(5.0, []), [Segment(0.0, 5.0)])

    def test_all_silence_keeps_nothing(self):
        self.assertEqual(keep_segments(5.0, [Segment(0.0, 5.0)], pad=0.0), [])


if __name__ == "__main__":
    unittest.main()
