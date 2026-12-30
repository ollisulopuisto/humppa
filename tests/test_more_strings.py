"""The low end is not one instrument: five strings, an upright, and a cello."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb, instruments, physics
from humppa.fretboard import Note

BPM = 96.0


def note(pitch):
    return [Note(pitch=pitch, start=0.0, dur=0.5, velocity=96)]


class Roster(unittest.TestCase):
    def test_a_five_string_bass_reaches_the_low_b(self):
        bass5 = instruments.INSTRUMENTS["five-string-bass"]
        self.assertEqual(bass5.lo, 23)
        self.assertEqual(bass5.board.tuning[0], 23)

    def test_a_five_string_bass_is_still_a_bass(self):
        bass5 = instruments.INSTRUMENTS["five-string-bass"]
        self.assertEqual(bass5.model, "fretboard")
        self.assertEqual(len(bass5.board.tuning), 5)

    def test_the_double_bass_sits_below_the_cello(self):
        upright = instruments.INSTRUMENTS["double-bass"]
        cello = instruments.INSTRUMENTS["cello"]
        self.assertLess(upright.lo, cello.lo)
        self.assertLess(upright.hi, cello.hi)

    def test_the_upright_has_no_frets_to_lean_on(self):
        # a double bass is played by position, not by fret number, so its board
        # stops where the hand stops: thumb position is a different technique
        upright = instruments.INSTRUMENTS["double-bass"]
        self.assertLessEqual(upright.board.max_fret, 12)

    def test_every_fretboard_instrument_covers_its_own_neck(self):
        for slug, instrument in instruments.INSTRUMENTS.items():
            if instrument.model != "fretboard":
                continue
            self.assertEqual(instrument.lo, instrument.board.tuning[0], slug)
            self.assertGreaterEqual(instrument.hi,
                                    instrument.board.tuning[-1] + instrument.board.max_fret,
                                    slug)

    def test_the_new_instruments_are_in_the_roster(self):
        for slug in ("five-string-bass", "double-bass", "cello"):
            self.assertIn(slug, instruments.ORDER)
            self.assertIn(slug, instruments.INSTRUMENTS)


class Ranges(unittest.TestCase):
    def test_the_low_b_is_playable_and_kept(self):
        bass5 = instruments.INSTRUMENTS["five-string-bass"]
        shaped = physics.apply(note(25), bass5, BPM)
        self.assertEqual([n.pitch for n in shaped], [25])
        self.assertEqual(physics.check(shaped, bass5, BPM), [])

    def test_a_note_below_the_low_b_comes_up_an_octave(self):
        bass5 = instruments.INSTRUMENTS["five-string-bass"]
        shaped = physics.apply(note(11), bass5, BPM)
        self.assertEqual([n.pitch for n in shaped], [23])

    def test_the_cello_reaches_its_own_top(self):
        cello = instruments.INSTRUMENTS["cello"]
        top = cello.board.tuning[-1] + cello.board.max_fret
        shaped = physics.apply(note(top), cello, BPM)
        self.assertEqual([n.pitch for n in shaped], [top])

    def test_the_upright_is_slower_to_move_than_a_bass_guitar(self):
        # a big instrument takes longer to shift: the hand budget is the
        # physical parameter the playability cost will read
        upright = instruments.INSTRUMENTS["double-bass"]
        bass = instruments.INSTRUMENTS["electric-bass"]
        self.assertLess(upright.board.shift_rate, bass.board.shift_rate)


if __name__ == "__main__":
    unittest.main()
