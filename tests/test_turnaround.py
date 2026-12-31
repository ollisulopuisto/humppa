"""A clip loops in Live, so its last bar leads back to its first. A file just ends."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, band, cli
from humppa import fretboard as fb
from humppa.instruments import INSTRUMENTS

TOMS = {50, 45, 43}


def demo(bars=16):
    return [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in cli.demo_line().tracks[0].notes if n.start < bars * 4.0]


def played(bars=16, **more):
    return band.arrange_band(demo(bars), 96.0, 4.0, bars, humanise=0.0, **more)


def last_bar(notes, bars=16):
    return [n for n in notes if n.start >= bars * 4.0 - 4.1]


class Turnaround(unittest.TestCase):
    def test_the_bass_walks_into_the_first_chord_again(self):
        """Em back to Am: the last note is a step from an A, not from an E."""
        got = played(loops=True)
        self.assertNotEqual(got.plan.chords[-1].root, got.plan.chords[0].root)
        last = max(got.notes("bass"), key=lambda n: n.start)
        away = (last.pitch - got.plan.chords[0].root) % 12
        self.assertIn(away, (1, 2, 10, 11), fb.pitch_name(last.pitch))

    def test_the_kit_fills_into_the_top(self):
        self.assertTrue({n.pitch for n in last_bar(played(loops=True).notes("drums"))} & TOMS)
        self.assertFalse({n.pitch for n in last_bar(played().notes("drums"))} & TOMS)

    def test_a_short_loop_is_not_a_fill_every_other_bar(self):
        drums = played(2, loops=True).notes("drums")
        self.assertFalse({n.pitch for n in drums} & TOMS)

    def test_only_the_last_bar_changes(self):
        once, looped = played(), played(loops=True)
        for role in band.BAND:
            early = [[n for n in got.notes(role) if n.start < 59.0] for got in (once, looped)]
            self.assertEqual(*early)

    def test_the_turnaround_is_clean_in_every_take(self):
        for take in range(len(band.TAKES)):
            got = played(loops=True, take=take)
            self.assertEqual(got.findings, [], got.take.name)

    def test_a_single_part_turns_round_too(self):
        parts = [arrange.arrange_for_role(demo(), 96.0, 4.0, 16, "drums",
                                          INSTRUMENTS["drum-kit"], loops=loops)[1].notes
                 for loops in (False, True)]
        self.assertFalse({n.pitch for n in last_bar(parts[0])} & TOMS)
        self.assertTrue({n.pitch for n in last_bar(parts[1])} & TOMS)


if __name__ == "__main__":
    unittest.main()
