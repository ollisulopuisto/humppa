"""The division pass asks what is sounding once per note, so the answer has to be cheap.

`division.split` walks the part it is dividing and, for every note in it, asks
which pitches the other parts are sounding at that moment. That is a window
query, and the answer is the same one `Space` gives: notes filed under the
quarter-beat slots they sound through, read only in the slots the window
touches. When the query instead scans every note of every part, the band path
is quadratic in the length of the music, and the division pass is most of the
arrangement time at 256 bars.

The tests here count note visits, not seconds: a count is the same number on
any machine, and a clock in a shared sandbox says very little. The second test
holds the fast answer to the slow one, so the speedup cannot change a note.
"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, division, instruments
from humppa import fretboard as fb
from humppa.space import Space

# How many notes each part in the counting test holds. Long enough that a scan
# per note is unmistakable, short enough that the test stays instant.
PART_NOTES = 200


class CountingNotes(list):
    """A note list that counts how many notes get visited walking it."""

    def __init__(self, notes=()):
        super().__init__(notes)
        self.visits = 0

    def __iter__(self):
        self.visits += len(self)
        return super().__iter__()


class LinearHeard:
    """The plain answer to the window query: look at every note of every part."""

    def __init__(self, parts):
        self.parts = parts

    def sounding(self, start, dur):
        return [(name, note.pitch) for name, notes in self.parts.items()
                for note in notes
                if note.start < start + dur and start < note.start + note.dur]


def counting_part(start_pitch):
    """One note per beat, rising, so neighbouring notes overlap in the window."""
    return CountingNotes(
        [fb.Note(pitch=start_pitch + (index % 12), start=index * 1.0, dur=1.0,
                 velocity=96)
         for index in range(PART_NOTES)])


def plan_for(bars, line_notes):
    return arrange.make_plan(line_notes, 96.0, 4.0, bars, None, None, None, None)


def random_part(rng, length, lo, hi):
    notes = []
    beat = 0.0
    while beat < length:
        dur = rng.choice((0.5, 1.0, 1.5, 2.0))
        notes.append(fb.Note(pitch=rng.randint(lo, hi), start=beat, dur=dur,
                             velocity=96))
        beat += rng.choice((0.5, 1.0, 1.5, 2.0))
    return notes


class TheQueryIsIndexed(unittest.TestCase):
    def test_the_division_pass_does_not_walk_every_part_for_every_note(self):
        """Dividing a part asks about a window, not about the whole band."""
        bars = PART_NOTES
        line = [fb.Note(pitch=60 + (index % 7), start=index * 1.0, dur=1.0,
                        velocity=96) for index in range(PART_NOTES)]
        plan = plan_for(bars, line)
        # Two parts are divided here rather than three: the keys path ends in
        # `_keep_the_third`, which is a separate pass over the bars, and this
        # test is about the window query the division asks while it walks a part.
        parts = {
            "line": counting_part(55),
            "bass": counting_part(40),
            "guitar": counting_part(52),
        }
        division.reconcile(
            parts, plan,
            {"bass": instruments.INSTRUMENTS["electric-bass"],
             "guitar": instruments.INSTRUMENTS["electric-guitar"]})
        visits = sum(notes.visits for notes in parts.values())
        # Each divided part may look at the others' notes once when it files
        # them under the beats they sound through. Every further visit is a scan
        # that should not be there: walking the whole band for each of 200 notes
        # per part is well over a hundred thousand.
        budget = 12 * len(parts) * PART_NOTES
        self.assertLess(
            visits, budget,
            f"the division pass visited {visits} notes to divide {len(parts)} "
            f"parts of {PART_NOTES}; the budget is {budget}, which allows each "
            "part to be filed once per divided part and no scan per note")

    def test_the_indexed_answer_matches_the_linear_one(self):
        """Two hundred random divisions, the fast answer against the slow one."""
        rng = random.Random(20270102)
        for _ in range(200):
            bars = 8
            length = bars * 4.0
            line = random_part(rng, length, 55, 72)
            plan = plan_for(bars, line)
            parts = {"line": line,
                     "bass": random_part(rng, length, 36, 55),
                     "guitar": random_part(rng, length, 48, 70),
                     "keys": random_part(rng, length, 60, 84)}
            role = rng.choice(("bass", "guitar", "keys"))
            instrument = {"bass": instruments.INSTRUMENTS["electric-bass"],
                          "guitar": instruments.INSTRUMENTS["electric-guitar"],
                          "keys": instruments.INSTRUMENTS["piano"]}[role]
            fast_space = Space()
            for name, notes in parts.items():
                fast_space.add(name, notes)
            fast = division.split(parts[role], instrument, fast_space, plan, role)
            slow = division.split(parts[role], instrument, LinearHeard(parts), plan,
                                  role)
            self.assertEqual(
                [(n.pitch, n.start, n.dur) for n in fast],
                [(n.pitch, n.start, n.dur) for n in slow],
                f"the indexed answer differs from the linear one for {role}")


if __name__ == "__main__":
    unittest.main()
