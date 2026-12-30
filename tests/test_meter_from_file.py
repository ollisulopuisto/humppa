"""A MIDI file says what metre it is in, and the file path has to hear it.

`smf.read` has parsed the time-signature event for a while, and the file command
never asked for it: `bar_len = 4.0` was a literal. So a 3/4 file of eight bars
was arranged as six bars of four, with every note in the wrong bar, and the plan
sheet said 4/4 as if the file had never said otherwise.

The metre is the file's, the tempo is the file's, and the piece ends where the
metre says it does.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, smf

BARS = 8


def midi_file(path, bar_len, signature, tempo=104.0, bars=BARS):
    track = smf.Track(name="Line", channel=3)
    for bar in range(bars):
        for index, offset in enumerate((0.0, 1.0, 2.0)):
            if offset >= bar_len:
                continue
            track.notes.append(smf.RawNote(69 + index % 3,
                                           bar * bar_len + offset, 0.5, 96, 3))
    smf.write(path, smf.MidiFile(ppq=480, tempo=tempo, tracks=[track],
                                 signature=signature))
    return path


class FilePath(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def arrange(self, bar_len, signature, name="line.mid"):
        source = midi_file(os.path.join(self.dir, name), bar_len, signature)
        out = os.path.join(self.dir, "band.mid")
        sheet = os.path.join(self.dir, "plan.md")
        code = cli.main(["--in", source, "--out", out, "--plan-md", sheet])
        self.assertEqual(code, 0)
        with open(sheet) as handle:
            return handle.read(), smf.read(out)

    def test_three_four_is_arranged_in_three_four(self):
        sheet, _midi = self.arrange(3.0, (3, 4))
        self.assertIn("3/4", sheet)
        self.assertIn(f"{BARS} bars", sheet)
        self.assertNotIn("4/4", sheet)

    def test_six_eight_is_six_eight_and_three_beats_wide(self):
        """6/8 is one bar of three quarter-note beats, not six."""
        sheet, _midi = self.arrange(3.0, (6, 8), name="six-eight.mid")
        self.assertIn("6/8", sheet)
        self.assertIn(f"{BARS} bars", sheet)

    def test_seven_eight_is_three_and_a_half_beats_wide(self):
        sheet, _midi = self.arrange(3.5, (7, 8), name="seven-eight.mid")
        self.assertIn("7/8", sheet)
        self.assertIn(f"{BARS} bars", sheet)

    def test_a_file_with_no_signature_is_still_four_four(self):
        sheet, _midi = self.arrange(4.0, (4, 4), name="plain.mid")
        self.assertIn("4/4", sheet)

    def test_nothing_is_written_past_the_last_bar_line(self):
        """A three-beat bar has no beat 3.5, and the piece ends at bar eight."""
        _sheet, midi = self.arrange(3.0, (3, 4))
        end = BARS * 3.0
        for track in midi.tracks:
            for note in track.notes:
                self.assertLess(note.start, end,
                                f"{track.name}: a note starts at beat {note.start:g}, "
                                f"past the end of the piece at {end:g}")
