"""The fingering check reports what is wrong with a part; it must not fall over on it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb


class Validate(unittest.TestCase):
    def test_overlapping_notes_on_a_missing_string_are_reported(self):
        note = fb.Note(pitch=40, start=0.0, dur=1.0, string=7, fret=0, finger=0)
        problems = fb.validate(fb.BASS, [note, note], 96.0)
        self.assertEqual(sum("does not exist" in p for p in problems), 2, problems)


if __name__ == "__main__":
    unittest.main()
