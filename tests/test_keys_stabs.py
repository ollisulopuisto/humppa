"""The keys should stab the off-beats when the music is loud.

An oom-pah is two parts: the bass owns the oom, and something has to answer with
a short pa between the beats. Whole-bar pads under a driving section are the
opposite of that, so in a loud section the keys attack the off-beats and get out
of the way.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import band as bandmod
from humppa import fretboard as fb
from humppa import styles


def dense_line(bars=8):
    """A busy line with a loud ending: the shape the stabs are for."""
    return [fb.Note(pitch=64 + (step % 4) * 2,
                    start=bar * 4.0 + step * (0.5 if bar >= bars // 2 else 1.0),
                    dur=0.4, velocity=112 if bar >= bars // 2 else 84)
            for bar in range(bars)
            for step in range(8 if bar >= bars // 2 else 4)]


def one_phrase_line():
    """Four bars: one phrase, and a piece with one phrase is never loud."""
    return [fb.Note(pitch=64, start=bar * 4.0, dur=3.0, velocity=60)
            for bar in range(4)]


class TheStyle(unittest.TestCase):
    def test_the_piano_stabs_the_off_beats_in_a_loud_section(self):
        """The pa of an oom-pah is between the beats, not on them."""
        comp = styles.style_for("piano", "comp")
        self.assertTrue(comp.loud_pattern)
        for beat in comp.loud_pattern:
            self.assertAlmostEqual(beat % 1.0, 0.5)

    def test_a_stab_is_short(self):
        """A stab that rings for a bar is a pad with a different name."""
        comp = styles.style_for("piano", "comp")
        self.assertLessEqual(comp.loud_dur, 0.35)

    def test_a_style_without_loud_stabs_keeps_its_own_pattern(self):
        """Only the instruments that have a loud pattern get one."""
        pad = styles.style_for("organ", "pad")
        self.assertIsNone(pad.loud_pattern)


class InThePart(unittest.TestCase):
    def keys(self, line, bars=8):
        arranged = bandmod.arrange_band(line, 96.0, 4.0, bars, humanise=0.0)
        return arranged, arranged.notes("harmony")

    def test_a_loud_section_stabs_the_off_beats(self):
        """Every keys attack in a loud bar is between the beats."""
        arranged, keys = self.keys(dense_line())
        loud_bars = [bar for bar in range(8)
                     if arranged.plan.section_of(bar).energy >= 0.7]
        self.assertTrue(loud_bars, "the test line has no loud section")
        for note in keys:
            bar = int(note.start // 4.0)
            if bar in loud_bars:
                self.assertAlmostEqual(note.start % 1.0, 0.5,
                                       msg=f"bar {bar + 1} keys note on the beat at {note.start}")

    def test_a_quiet_section_keeps_the_block_chords(self):
        """The oom-pah is for the loud part; a quiet bar is still comped."""
        arranged, keys = self.keys(dense_line())
        quiet_bars = [bar for bar in range(8)
                      if arranged.plan.section_of(bar).energy < 0.7]
        self.assertTrue(quiet_bars, "the test line has no quiet section")
        on_the_beat = [n for n in keys
                       if int(n.start // 4.0) in quiet_bars
                       and abs(n.start % 1.0) < 1e-6]
        self.assertTrue(on_the_beat, "the quiet bars have no chord on a beat")

    def test_a_quiet_piece_is_never_stabbed(self):
        """Nothing stabs when nothing is loud."""
        arranged, keys = self.keys(one_phrase_line(), bars=4)
        self.assertFalse([bar for bar in range(4)
                          if arranged.plan.section_of(bar).energy >= 0.7])
        for note in keys:
            self.assertLess(abs(note.start % 1.0), 1e-6)

    def test_the_plan_says_the_keys_stab(self):
        """A reader of the plan sheet can see why the keys play short."""
        arranged, _keys = self.keys(dense_line())
        said = [d for d in arranged.plan.decisions
                if d.kind == "style" and "keys" in d.where]
        self.assertTrue(said)
        self.assertIn("stab", " ".join(d.choice + " " + d.why for d in said).lower())


if __name__ == "__main__":
    unittest.main()
