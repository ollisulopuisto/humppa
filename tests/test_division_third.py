"""The tone that names the chord, put back when the division took it away.

`_keep_the_third` walks the bars and restores a root or a third that the
division moved off. A bar can lose both at once - the bass and the guitar can
take every tone of the chord between them and leave the keys on none of them -
and restoring two tones from one bar is where the pass used to break: it picked
the bar's top note for the first tone, and the second time round that note was
no longer in the part, so the index it looked it up by raised ValueError.

These tests hold the pass to the musical outcome rather than to the shape of
the loop: after it runs, the bar holds both the tones that name the chord, no
two of its notes are on the same pitch, and every note is still in the keys'
band.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import division
from humppa import fretboard as fb
from humppa.harmony import Chord

KEYS_BAND = (60, 84)


class StubPlan:
    """A plan with one chord and one bar: everything `_keep_the_third` asks for."""

    def __init__(self, chord, bars=1, bar_len=4.0):
        self.chord = chord
        self.bars = bars
        self.bar_len = bar_len
        self.bands = {"keys": KEYS_BAND}
        self.decisions = []

    def chord_at(self, at):
        return self.chord

    def decide(self, *args, **kwargs):
        self.decisions.append((args, kwargs))


def notes(*pitches):
    return [fb.Note(pitch=pitch, start=0.5, dur=2.0, velocity=96) for pitch in pitches]


def classes(part):
    return {note.pitch % 12 for note in part}


class BothTonesMissing(unittest.TestCase):
    def test_a_bar_that_lost_its_root_and_its_third_gets_both_back(self):
        """The bass and the guitar hold the fifth and the second; the keys hold neither."""
        plan = StubPlan(Chord(root=0, quality=""))       # C major: C, E, G
        parts = {
            "bass": notes(55),                           # G, the fifth
            "guitar": notes(62),                         # D, the ninth, not a tone
            "keys": notes(67, 71, 74),                   # G, B, D: no root, no third
        }
        out = division._keep_the_third(parts, plan)
        keys = out["keys"]
        self.assertEqual(classes(keys) & {0, 4}, {0, 4},
                         f"the bar still does not hold the root and the third: "
                         f"{sorted(classes(keys))}")
        pitches = [note.pitch for note in keys]
        self.assertEqual(len(set(pitches)), len(pitches),
                         f"two keys notes ended up on one pitch: {sorted(pitches)}")
        for pitch in pitches:
            self.assertTrue(KEYS_BAND[0] <= pitch <= KEYS_BAND[1],
                            f"{pitch} is outside the keys' band")

    def test_a_bar_that_lost_only_its_third_gets_it_back(self):
        """One tone missing is the case the pass already handled; it stays handled."""
        plan = StubPlan(Chord(root=0, quality=""))       # C major: C, E, G
        parts = {
            "bass": notes(48),                           # C, the root
            "guitar": notes(55),                         # G, the fifth
            "keys": notes(67, 74),                       # G, D: the third is missing
        }
        out = division._keep_the_third(parts, plan)
        self.assertIn(4, classes(out["keys"]),
                      f"the third was not restored: {sorted(classes(out['keys']))}")


if __name__ == "__main__":
    unittest.main()
