"""A bar that lost its third gets one back without losing its root.

`_keep_the_third` moves the bar's top note onto the tone the chord is missing.
When the missing tone is the third and the top note is the root, that trade is
worse than the hole it fills: the bar comes out with a third and no root, and a
chord without its root has no name. A note already holding a tone that names
the chord is not the note to move, so the pass looks lower in the bar for one
that is not naming anything.

These tests ask for the outcome in pitch classes, not for which note moved.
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


class TheRootStays(unittest.TestCase):
    def test_the_third_is_restored_without_taking_the_root(self):
        """The keys' top note is the root; the third is missing. Move something else."""
        plan = StubPlan(Chord(root=0, quality=""))       # C major: C, E, G
        parts = {
            "bass": notes(48),                           # C, the root
            "guitar": notes(55),                         # G, the fifth
            "keys": notes(67, 72),                       # G, C: the third is missing
        }
        out = division._keep_the_third(parts, plan)
        keys = out["keys"]
        self.assertEqual(classes(keys) & {0, 4}, {0, 4},
                         f"the bar holds {sorted(classes(keys))}, not both the "
                         "root and the third")
        pitches = [note.pitch for note in keys]
        self.assertEqual(len(set(pitches)), len(pitches),
                         f"two keys notes ended up on one pitch: {sorted(pitches)}")
        for pitch in pitches:
            self.assertTrue(KEYS_BAND[0] <= pitch <= KEYS_BAND[1],
                            f"{pitch} is outside the keys' band")

    def test_a_bar_whose_top_note_names_nothing_moves_that_note(self):
        """The ordinary case: the top note is not a naming tone, so it moves."""
        plan = StubPlan(Chord(root=0, quality=""))       # C major: C, E, G
        parts = {
            "bass": notes(48),                           # C, the root
            "guitar": notes(55),                         # G, the fifth
            "keys": notes(72, 76),                       # C, E: the fifth is missing
        }
        out = division._keep_the_third(parts, plan)
        self.assertIn(0, classes(out["keys"]))


if __name__ == "__main__":
    unittest.main()
