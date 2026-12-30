"""The drum part: one hit per drum at a time, and a fill that replaces the backbeat."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import parts
from humppa.plan import build_sections
from humppa.styles import style_for

BARS = 8
BAR_LEN = 4.0


def drum_part(energy_plan=None, slug="drum-kit", style=None):
    from humppa.harmony import Chord
    from humppa.plan import Plan
    sections = build_sections(BARS)
    if energy_plan:
        for section, energy in zip(sections, energy_plan, strict=False):
            section.energy = energy
    plan = Plan(bpm=96.0, bar_len=BAR_LEN, bars=BARS, tonic=9, mode="minor",
                sections=sections, chords=[Chord(9, "m")] * BARS)
    return parts.drums_part(plan, style_for(slug, style))


class DrumTest(unittest.TestCase):
    def test_no_drum_is_hit_twice_on_the_same_tick(self):
        """A doubled hit is two notes at one instant: a listener hears a flam."""
        for energies in (None, (0.45, 0.85), (0.9, 0.9), (0.4, 0.4)):
            part = drum_part(energies)
            seen = {}
            for note in part.notes:
                key = (note.pitch, round(note.start, 4))
                self.assertNotIn(key, seen,
                                 f"{key} hit twice in {energies}")
                seen[key] = note.velocity

    def test_the_fill_ends_every_section_but_the_last(self):
        """A fill leads somewhere. The last bar of the piece leads nowhere."""
        part = drum_part((0.45, 0.85))
        sections = build_sections(BARS)
        for section in sections[:-1]:
            self.assertTrue(section.fill, f"section {section.name} has no fill")
            last = (section.end_bar - 1) * BAR_LEN
            hits = sorted(n.start - last for n in part.notes
                          if last <= n.start < last + BAR_LEN)
            fill = [beat for beat in hits if 3.0 <= beat < 4.0]
            self.assertGreaterEqual(len(set(fill)), 4, fill)
        ending = sections[-1]
        self.assertFalse(ending.fill, "the last section ends with a fill")
        self.assertEqual(ending.state, "ending")
        last = (ending.end_bar - 1) * BAR_LEN
        # the backbeat still plays there; what a fill adds is the sixteenths
        # between the beats, played on the snare and the toms. The hats are left
        # out of this: a loud section plays sixteenth hats, and those are a
        # pattern rather than a fill.
        fill_pitches = {38, 50, 45, 43}
        sixteenths = [n for n in part.notes
                      if last <= n.start < last + BAR_LEN
                      and n.pitch in fill_pitches
                      and round((n.start - last) % 0.5, 4) not in (0.0,)]
        self.assertEqual(sixteenths, [], "the last bar still fills")

    def test_a_bar_that_is_not_a_section_end_keeps_its_backbeat(self):
        part = drum_part((0.45, 0.85))
        starts = {round(n.start, 4) for n in part.notes if n.pitch == 38}
        self.assertIn(1.0, starts, "beat 2 snare missing in the first bar")
        self.assertIn(5.0, starts, "beat 2 snare missing in the second bar")


if __name__ == "__main__":
    unittest.main()
