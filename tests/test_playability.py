"""How hard a thing is to play, as a number the arranger can choose with."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb
from humppa import playability


def grip(board, pitches, position):
    """The fingering of a chord at one hand position, or None if it is not one."""
    return playability.grip(board, pitches, position)


class Stretch(unittest.TestCase):
    def test_a_chord_inside_one_hand_costs_less_than_one_that_needs_a_stretch(self):
        inside = grip(fb.GUITAR, [40, 45, 50], position=0)
        stretched = grip(fb.GUITAR, [40, 46, 52], position=0)
        self.assertIsNotNone(inside)
        self.assertLess(playability.cost(inside), playability.cost(stretched))

    def test_a_chord_wider_than_the_hand_is_refused_not_scored(self):
        # five frets apart on adjacent strings is not a chord anybody plays
        self.assertIsNone(grip(fb.GUITAR, [40, 47, 54], position=0))

    def test_a_low_fret_chord_is_cheaper_than_one_high_up_the_neck(self):
        low = grip(fb.BASS, [28, 33], position=1)
        high = grip(fb.BASS, [52, 57], position=18)
        self.assertLess(playability.cost(low), playability.cost(high))


class OpenStrings(unittest.TestCase):
    def test_an_open_string_is_cheaper_than_the_same_note_stopped(self):
        open_voicing = grip(fb.GUITAR, [40, 45, 52], position=0)     # E and A open
        stopped = grip(fb.GUITAR, [41, 45, 52], position=1)
        self.assertIsNotNone(open_voicing)
        self.assertLess(playability.cost(open_voicing), playability.cost(stopped))

    def test_a_barre_is_paid_for(self):
        barred = grip(fb.GUITAR, [41, 48, 53], position=1)           # F, C, F: one finger across
        self.assertIsNotNone(barred)
        self.assertGreater(playability.cost(barred), 0)


class Shifts(unittest.TestCase):
    def test_moving_one_fret_costs_less_than_moving_five(self):
        near = playability.move_cost(fb.GUITAR, 5, 6, gap_beats=1.0, bpm=96.0)
        far = playability.move_cost(fb.GUITAR, 5, 10, gap_beats=1.0, bpm=96.0)
        self.assertLess(near, far)

    def test_a_move_that_has_no_time_to_happen_is_impossible(self):
        self.assertIsNone(playability.move_cost(fb.GUITAR, 2, 12, gap_beats=0.0, bpm=96.0))

    def test_a_slower_instrument_pays_more_for_the_same_move(self):
        # the bass hand travels slower than the guitar hand, so the same move
        # across the same gap costs it more
        bass = playability.move_cost(fb.BASS, 3, 8, gap_beats=0.5, bpm=96.0)
        guitar = playability.move_cost(fb.GUITAR, 3, 8, gap_beats=0.5, bpm=96.0)
        self.assertGreater(bass, guitar)


class Choosing(unittest.TestCase):
    def test_the_easiest_of_several_voicings_is_chosen(self):
        options = [grip(fb.GUITAR, [41, 46, 51], position=1),
                   grip(fb.GUITAR, [40, 45, 52], position=0),
                   grip(fb.GUITAR, [43, 48, 53], position=3)]
        best = playability.cheapest(options)
        self.assertIsNotNone(best)
        self.assertLessEqual(playability.cost(best),
                             min(playability.cost(option) for option in options if option))

    def test_nothing_to_choose_from_is_none(self):
        self.assertIsNone(playability.cheapest([None, None]))


class Folding(unittest.TestCase):
    def test_a_voicing_wider_than_two_hands_is_folded_into_one(self):
        # an eleventh is a stretch, a thirteenth is two hands: the top note
        # comes down an octave, which keeps the chord and loses nothing
        folded = playability.fold_into_span([48, 60, 64, 67, 79])
        self.assertEqual(folded, [48, 52, 55, 60])
        self.assertTrue(playability.within_keyboard_span(folded))

    def test_a_voicing_inside_the_span_is_left_alone(self):
        self.assertEqual(playability.fold_into_span([60, 64, 67, 72]), [60, 64, 67, 72])

    def test_folding_keeps_every_pitch_class(self):
        # a note that folds onto itself is one note, but no pitch class of the
        # chord goes missing
        folded = playability.fold_into_span([48, 60, 64, 67, 79])
        self.assertEqual({pitch % 12 for pitch in folded},
                         {pitch % 12 for pitch in [48, 60, 64, 67, 79]})


class Keyboards(unittest.TestCase):
    def test_a_hand_span_on_a_keyboard_is_an_octave(self):
        self.assertTrue(playability.within_keyboard_span([60, 64, 67, 72]))
        self.assertFalse(playability.within_keyboard_span([60, 64, 67, 84]))

    def test_a_keyboard_voicing_inside_the_span_is_cheaper(self):
        inside = playability.keyboard_cost([60, 64, 67, 72], previous=[60, 64, 67])
        spread = playability.keyboard_cost([48, 64, 79, 84], previous=[60, 64, 67])
        self.assertLess(inside, spread)


if __name__ == "__main__":
    unittest.main()
