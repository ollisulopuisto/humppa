"""A busy bar gets two chords, and the arrival is earned rather than stepped to.

One chord a bar is a grid, and a bass that walks into the next chord without
anything preparing it arrives instead of landing. In a loud section the second
half of the bar gets its own chord: the dominant of the chord the next bar lands
on, which is the oldest way in music of making an arrival sound like one.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, cli, harmony
from humppa import band as bandmod
from humppa import fretboard as fb
from humppa.harmony import Chord


def demo_notes():
    raw = cli.demo_line().tracks[0].notes
    return [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in raw]


class TheChordBefore(unittest.TestCase):
    def test_the_chord_before_an_arrival_is_its_dominant(self):
        """Into D minor, A7: the ear hears the Dm coming and it still lands."""
        got = harmony.second_chord(Chord(9, "m"), Chord(2, "m"))
        self.assertIsNotNone(got)
        chord, why = got
        self.assertEqual(chord.name(), "A7")
        self.assertIn("D", why)

    def test_a_bar_that_holds_the_same_chord_gets_no_second_one(self):
        self.assertIsNone(harmony.second_chord(Chord(9, "m"), Chord(9, "m")))

    def test_the_dominant_is_skipped_when_it_is_already_playing(self):
        """E7 into Am: the chord that prepares the arrival is the one playing."""
        self.assertIsNone(harmony.second_chord(Chord(4, "7"), Chord(9, "m")))


class InThePlan(unittest.TestCase):
    def plan(self):
        return arrange.make_plan(demo_notes(), 96.0, 4.0, 16)

    def loud_changing_bars(self, plan):
        return [bar for bar in range(plan.bars - 1)
                if plan.section_of(bar).energy >= 0.7
                and plan.chords[bar].name() != plan.chords[bar + 1].name()]

    def test_a_loud_bar_whose_line_the_dominant_holds_carries_two(self):
        plan = self.plan()
        found = self.loud_changing_bars(plan)
        self.assertTrue(found, "the demo has no loud bar that changes chord")
        self.assertTrue([bar for bar in found if plan.halves[bar] is not None],
                        "no loud bar carries a second chord")

    def test_the_second_chord_never_puts_the_line_a_step_over_its_root(self):
        """A melody note a step over the new root fights the root the bass plays."""
        plan = self.plan()
        line = demo_notes()
        for bar in range(plan.bars - 1):
            half = plan.halves[bar]
            if half is None:
                continue
            second = [n for n in line
                      if bar * 4.0 + 2.0 <= n.start < (bar + 1) * 4.0]
            for note in second:
                self.assertNotIn((note.pitch - half.root) % 12, (1, 2),
                                 f"bar {bar + 1}: {fb.pitch_name(note.pitch)} "
                                 f"is a step over {half.name()}'s root")

    def test_a_quiet_bar_keeps_one_chord(self):
        plan = self.plan()
        for bar in range(plan.bars - 1):
            if plan.section_of(bar).energy < 0.7:
                self.assertIsNone(plan.halves[bar], f"bar {bar + 1} was split")

    def test_chord_at_says_which_chord_is_sounding(self):
        plan = self.plan()
        bar = next(b for b in range(plan.bars - 1) if plan.halves[b] is not None)
        self.assertEqual(plan.chord_at(bar * 4.0).name(), plan.chords[bar].name())
        self.assertEqual(plan.chord_at(bar * 4.0 + 2.0).name(), plan.halves[bar].name())

    def test_the_plan_says_why_the_bar_has_two(self):
        plan = self.plan()
        self.assertTrue([d for d in plan.decisions
                         if d.kind == "chord" and "second half" in d.where])


class InTheParts(unittest.TestCase):
    def band(self):
        return bandmod.arrange_band(demo_notes(), 96.0, 4.0, 16, humanise=0.0)

    def split_bar(self, arranged):
        return next(b for b in range(arranged.plan.bars - 1)
                    if arranged.plan.halves[b] is not None)

    def test_the_keys_play_the_second_chord_in_the_second_half(self):
        arranged = self.band()
        bar = self.split_bar(arranged)
        half = arranged.plan.halves[bar]
        notes = [n for n in arranged.notes("harmony")
                 if bar * 4.0 + 2.0 <= n.start < (bar + 1) * 4.0]
        self.assertTrue(notes, "the keys are silent in the second half")
        for note in notes:
            self.assertIn(note.pitch % 12, half.pcs,
                          f"{fb.pitch_name(note.pitch)} is not in {half.name()}")

    def test_the_bass_plays_the_root_of_the_second_chord(self):
        arranged = self.band()
        bar = self.split_bar(arranged)
        half = arranged.plan.halves[bar]
        roots = [n for n in arranged.notes("bass")
                 if bar * 4.0 + 2.0 <= n.start < (bar + 1) * 4.0
                 and n.pitch % 12 == half.root]
        self.assertTrue(roots, f"the bass never plays {half.name()}'s root")


if __name__ == "__main__":
    unittest.main()
