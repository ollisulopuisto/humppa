"""A loud section is a different pattern, not the same one played louder.

The form reader already measures what a section is worth: an A section at 0.45,
a B at 0.85. The guitar and the drums used to answer that with velocity and
register only, so the band sounded like one arrangement with the volume moving.
A section that is loud should be a different pattern.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, drummap
from humppa import fretboard as fb
from humppa import parts, styles
from humppa.instruments import INSTRUMENTS
from humppa.space import Space


def line(bars=8):
    """Four quiet bars, then four loud ones, the shape the contrast is for."""
    notes = []
    for bar in range(bars):
        loud = bar >= bars // 2
        for step in range(8 if loud else 4):
            notes.append(fb.Note(pitch=64 + (step % 4) * 2,
                                 start=bar * 4.0 + step * (0.5 if loud else 1.0),
                                 dur=0.4, velocity=112 if loud else 84))
    return notes


class Fixture(unittest.TestCase):
    def setUp(self):
        self.plan = arrange.make_plan(line(), 96.0, 4.0, 8)
        self.quiet = 0
        self.loud = next(bar for bar in range(8)
                         if self.plan.section_of(bar).energy >= 0.7)

    def starts(self, notes, bar, pitch=None):
        return sorted(round(n.start - bar * 4.0, 3) for n in notes
                      if bar * 4.0 <= n.start < (bar + 1) * 4.0
                      and (pitch is None or n.pitch == pitch))


class Drums(Fixture):
    def drums(self):
        style = styles.style_for("drum-kit", "rock")
        return parts.drums_part(self.plan, style, drummap.GM).notes

    def test_a_loud_bar_plays_a_busier_pattern_than_a_quiet_one(self):
        """The hats are the clearest tell: eighths become sixteenths."""
        notes = self.drums()
        quiet = self.starts(notes, self.quiet, drummap.GM.note_for("hat"))
        loud = self.starts(notes, self.loud, drummap.GM.note_for("hat"))
        self.assertLess(len(quiet), len(loud),
                        f"the loud bar has {len(loud)} hats, the quiet {len(quiet)}")

    def test_the_loud_pattern_is_the_one_the_map_calls_busy(self):
        """The kit answers a loud section with the busy pattern, not the rock one."""
        notes = self.drums()
        kicks = self.starts(notes, self.loud, drummap.GM.note_for("kick"))
        self.assertIn(1.5, kicks, "the busy pattern's kick on the and of 2 is missing")

    def test_a_quiet_bar_keeps_the_styles_own_pattern(self):
        notes = self.drums()
        kicks = self.starts(notes, self.quiet, drummap.GM.note_for("kick"))
        self.assertEqual(kicks, [0.0, 2.0])

    def test_the_plan_says_the_kit_changed_pattern(self):
        self.drums()
        said = [d for d in self.plan.decisions
                if d.kind == "groove" and "busy" in d.choice]
        self.assertTrue(said, "the drums changed pattern and did not say so")


class Guitar(Fixture):
    def guitar(self):
        instrument = INSTRUMENTS["electric-guitar"]
        style = styles.style_for("electric-guitar", "heavy")
        return parts.guitar_part(self.plan, Space(), instrument, style,
                                 __import__("random").Random(7)).notes

    def test_the_guitar_chugs_between_the_beats_in_a_loud_section(self):
        """On the beat in the quiet bars, on the beat and off it in the loud ones."""
        notes = self.guitar()
        loud = self.starts(notes, self.loud)
        self.assertTrue([beat for beat in loud if abs(beat % 1.0 - 0.5) < 1e-6],
                        f"nothing off the beat in the loud bar: {loud}")

    def test_a_quiet_bar_stays_on_the_beat(self):
        notes = self.guitar()
        quiet = self.starts(notes, self.quiet)
        self.assertTrue(quiet, "the guitar is silent in the quiet bar")
        for beat in quiet:
            self.assertAlmostEqual(beat % 1.0, 0.0, msg=f"off the beat in a quiet bar: {beat}")

    def test_the_loud_section_is_busier_than_the_quiet_one(self):
        notes = self.guitar()
        self.assertGreater(len(self.starts(notes, self.loud)),
                           len(self.starts(notes, self.quiet)))


if __name__ == "__main__":
    unittest.main()
