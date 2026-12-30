"""The built-in line is a line: one note at a time, the way a singer sings it.

The demo repeats its phrase at the same pitch a phrase later, and the repeat of
the first note lands on the same beat as the phrase's own last note: the held A4
that ends the phrase, and a one-beat copy of the A4 it opens with. Two notes at
one onset are not a line, and which of them survives the reduction is then an
accident of ordering rather than a decision.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, smf


class TheDemoLine(unittest.TestCase):
    def test_no_two_notes_start_at_the_same_beat(self):
        notes = cli.demo_line().tracks[0].notes
        starts = [round(n.start, 4) for n in notes]
        duplicates = {start for start in starts if starts.count(start) > 1}
        self.assertEqual(duplicates, set(), f"two notes start at {sorted(duplicates)}")

    def test_the_file_command_reads_the_whole_demo_line(self):
        """Reducing the demo to a line must not lose a note of it."""
        midi = cli.demo_line()
        self.assertEqual(len(smf.melody_line(midi)), len(midi.tracks[0].notes))


if __name__ == "__main__":
    unittest.main()
