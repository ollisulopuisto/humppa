"""The low end is not one instrument: five strings, an upright, and a cello."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import instruments, physics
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


class Articulations(unittest.TestCase):
    def test_the_cello_can_bow_two_strings_at_once(self):
        cello = instruments.INSTRUMENTS["cello"]
        self.assertEqual(cello.articulation("bowed").polyphony, 2)

    def test_the_cello_can_also_pluck_one_note(self):
        # pizzicato is the other mode: a single plucked note instead of the bow
        cello = instruments.INSTRUMENTS["cello"]
        self.assertEqual(cello.articulation("pizzicato").polyphony, 1)

    def test_a_plucked_note_is_shorter_than_a_bowed_one(self):
        cello = instruments.INSTRUMENTS["cello"]
        self.assertLess(cello.articulation("pizzicato").min_dur,
                        cello.articulation("bowed").min_dur)

    def test_a_plucked_note_needs_no_room_to_change_bow_direction(self):
        cello = instruments.INSTRUMENTS["cello"]
        self.assertEqual(cello.articulation("pizzicato").min_gap, 0.0)
        self.assertGreater(cello.articulation("bowed").min_gap, 0.0)

    def test_the_articulation_is_named_in_the_same_place_as_the_instrument(self):
        cello = instruments.INSTRUMENTS["cello"]
        self.assertEqual(cello.articulation("pizzicato").name, "cello, pizzicato")

    def test_an_instrument_that_is_not_bowed_has_no_articulations(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        with self.assertRaises(ValueError) as caught:
            bass.articulation("pizzicato")
        self.assertIn("electric bass", str(caught.exception))

    def test_an_unknown_articulation_says_what_there_is(self):
        cello = instruments.INSTRUMENTS["cello"]
        with self.assertRaises(ValueError) as caught:
            cello.articulation("col legno")
        self.assertIn("bowed", str(caught.exception))
        self.assertIn("pizzicato", str(caught.exception))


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

    def test_the_upright_has_a_shorter_neck_and_a_wider_hand(self):
        # what makes an upright a different instrument to write for is where
        # the hand can be, not how fast it travels: the neck ends at the
        # twelfth position and one hand covers more of it
        upright = instruments.INSTRUMENTS["double-bass"]
        bass = instruments.INSTRUMENTS["electric-bass"]
        self.assertLess(upright.board.max_fret, bass.board.max_fret)
        self.assertGreater(upright.board.span, bass.board.span)


if __name__ == "__main__":
    unittest.main()
