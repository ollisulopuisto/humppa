import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import feel, meter
from humppa.fretboard import Note


class Meter(unittest.TestCase):
    def test_four_four_kicks_and_backbeat(self):
        self.assertEqual(meter.primary_beats(4), [0, 2])
        self.assertEqual(meter.backbeat(4), [1, 3])

    def test_three_four(self):
        self.assertEqual(meter.primary_beats(3), [0])
        self.assertEqual(meter.backbeat(3), [1])

    def test_six_eight(self):
        self.assertEqual(meter.primary_beats(6), [0, 3])
        self.assertEqual(meter.backbeat(6), [3])


class Feel(unittest.TestCase):
    def setUp(self):
        self.notes = [Note(pitch=60, start=0.0, dur=1.0, velocity=100),
                      Note(pitch=64, start=0.5, dur=0.5, velocity=80)]

    def test_it_keeps_every_note(self):
        out = feel.humanise(self.notes)
        self.assertEqual(len(out), len(self.notes))
        self.assertEqual([n.pitch for n in out], [60, 64])

    def test_swing_moves_the_offbeat_later_and_nothing_else(self):
        out = feel.humanise(self.notes, amount=0.0, swing=0.6)
        self.assertAlmostEqual(out[0].start, 0.0)
        self.assertGreater(out[1].start, 0.5)

    def test_it_is_deterministic_for_a_seed(self):
        first = feel.humanise(self.notes, seed=3)
        second = feel.humanise(self.notes, seed=3)
        self.assertEqual([n.start for n in first], [n.start for n in second])

    def test_velocity_curve_lifts_or_lowers_and_stays_in_range(self):
        lifted = feel.humanise(self.notes, curve=-0.5, amount=0.0)
        self.assertGreater(lifted[1].velocity, 80)
        self.assertLessEqual(lifted[0].velocity, 127)
        pushed = feel.humanise(self.notes, curve=0.5, amount=0.0)
        self.assertLess(pushed[1].velocity, 80)
        self.assertGreaterEqual(pushed[0].velocity, 1)

    def test_nothing_to_do_returns_the_same_list(self):
        self.assertIs(feel.humanise(self.notes, amount=0, swing=0, strum=0, curve=0),
                      self.notes)

    def test_humanise_and_offset_clamp_same_string_overlaps(self):
        tight = [
            Note(pitch=40, start=0.0, dur=1.0, string=0, fret=0, velocity=96),
            Note(pitch=45, start=1.0, dur=1.0, string=0, fret=5, velocity=96),
        ]
        for out in (feel.humanise(tight, amount=1.0, seed=1),
                    feel.offset(tight, 0.008)):
            self.assertLessEqual(out[0].start + out[0].dur, out[1].start)


if __name__ == "__main__":
    unittest.main()
