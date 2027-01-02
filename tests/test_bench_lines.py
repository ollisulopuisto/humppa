"""The listening bench needs a fixed, redistributable set of varied lines."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))

from lines import LINES

from humppa import band

REQUIRED_TAGS = {
    "slow", "fast", "3/4", "7/8", "major", "minor", "modal",
    "sparse", "busy", "bassline", "riff",
}


class BenchLinesTest(unittest.TestCase):
    def test_twenty_lines_with_unique_names(self):
        self.assertEqual(len(LINES), 20)
        names = [line.name for line in LINES]
        self.assertEqual(len(set(names)), len(names))

    def test_every_required_tag_is_covered(self):
        tags = {tag for line in LINES for tag in line.tags}
        self.assertEqual(REQUIRED_TAGS - tags, set())

    def test_lines_fit_their_tempo_metre_and_bars(self):
        for line in LINES:
            self.assertGreater(line.bpm, 0, line.name)
            self.assertGreaterEqual(line.bars, 4, line.name)
            limit = line.bars * line.bar_len
            starts = [note.start for note in line.notes]
            self.assertEqual(starts, sorted(starts), line.name)
            self.assertEqual(len(starts), len(set(starts)), f"{line.name}: two notes at once")
            for note in line.notes:
                self.assertGreaterEqual(note.start, 0, line.name)
                self.assertLessEqual(note.end, limit + 1e-6, line.name)
                self.assertTrue(0 <= note.pitch <= 127, line.name)
            self.assertEqual(line.bar_len, line.signature[0] * 4.0 / line.signature[1],
                             line.name)

    def test_every_line_arranges_into_a_band(self):
        for line in LINES:
            played = band.arrange_band(
                list(line.notes), line.bpm, line.bar_len, line.bars,
                metre=line.signature)
            self.assertEqual(len(played.plan.chords), line.bars, line.name)
            for role in ("bass", "rhythm", "harmony", "drums"):
                self.assertIn(role, played.parts, f"{line.name}: no {role}")
                self.assertTrue(played.parts[role].part.notes,
                                f"{line.name}: empty {role}")


if __name__ == "__main__":
    unittest.main()
