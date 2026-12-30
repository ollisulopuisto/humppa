"""A rocking organ: a loud pattern, and a registration that decides the sound.

The organ is the one instrument in the roster that cannot change its dynamics:
a drawbar is on or off, so a note is as loud as the registration makes it. That
is why a Hammond in a rock band does not get louder for the chorus, it changes
what it is doing: shorter, harder chords, and more of them.

So the organ needs two things it does not have. A loud pattern of its own, the
way the keys got off-beat stabs, instead of holding its pad through the loud
half. And a registration, the drawbar set, which decides how the chord is
doubled: a full rock registration puts the octave and the fifth on top of it,
where a jazz registration leaves the chord as the voice leading wrote it.
"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, instruments, parts, styles
from humppa import fretboard as fb
from humppa.instruments import INSTRUMENTS
from humppa.space import Space

BARS = 8


def line(bars=BARS):
    """Four quiet bars, then four loud ones: where the organ has to rock."""
    return [fb.Note(pitch=64 + (step % 4) * 2,
                    start=bar * 4.0 + step * (0.5 if bar >= bars // 2 else 1.0),
                    dur=0.4, velocity=112 if bar >= bars // 2 else 84)
            for bar in range(bars)
            for step in range(8 if bar >= bars // 2 else 4)]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.line = line()
        self.plan = arrange.make_plan(self.line, 96.0, 4.0, BARS)
        self.loud = next(bar for bar in range(BARS)
                         if self.plan.section_of(bar).energy >= 0.7)
        self.quiet = 0
        self.space = Space()
        self.space.add("line", self.line)

    def organ(self, style="rock", registration=None):
        instrument = INSTRUMENTS["organ"]
        if registration is not None:
            instrument = instruments.registration(instrument, registration)
        return parts.keys_part(self.plan, self.space, instrument,
                               styles.style_for("organ", style),
                               random.Random(7)).notes

    def in_bar(self, notes, bar):
        return [n for n in notes
                if bar * 4.0 - 1e-6 <= n.start < (bar + 1) * 4.0 - 1e-6]


class LoudPattern(Fixture):
    def test_the_organ_has_a_rock_style(self):
        style = styles.style_for("organ", "rock")
        self.assertEqual(style.slug, "rock")
        self.assertIsNotNone(style.loud_pattern,
                             "the rock organ has nothing different to play when it is loud")

    def test_it_attacks_more_in_a_loud_bar_than_in_a_quiet_one(self):
        notes = self.organ()
        quiet = {round(n.start, 3) for n in self.in_bar(notes, self.quiet)}
        loud = {round(n.start, 3) for n in self.in_bar(notes, self.loud)}
        self.assertLess(len(quiet), len(loud))

    def test_it_stops_holding_the_pad_through_the_loud_bar(self):
        """A pad through the chorus is the thing the organ is not doing."""
        notes = self.in_bar(self.organ(), self.loud)
        self.assertTrue(notes)
        for note in notes:
            self.assertLess(note.dur, self.plan.bar_len / 2,
                            f"beat {note.start:g}: the organ holds a pad in the loud bar")

    def test_a_quiet_bar_still_gets_the_pad(self):
        notes = self.in_bar(self.organ(), self.quiet)
        self.assertTrue(notes)
        self.assertGreater(max(n.dur for n in notes), self.plan.bar_len / 2)


class Registration(Fixture):
    def test_a_full_registration_puts_the_octave_and_the_fifth_on_the_chord(self):
        jazz = self.in_bar(self.organ(registration="jazz"), self.loud)
        full = self.in_bar(self.organ(registration="full"), self.loud)
        self.assertTrue(jazz and full)
        self.assertGreater(len(full), len(jazz),
                           "the full registration added nothing to the chord")
        self.assertGreater(max(n.pitch for n in full) - min(n.pitch for n in full),
                           max(n.pitch for n in jazz) - min(n.pitch for n in jazz))

    def test_the_registration_is_a_named_set_and_not_a_free_number(self):
        self.assertIn("full", instruments.REGISTRATIONS)
        self.assertIn("jazz", instruments.REGISTRATIONS)
        with self.assertRaises(ValueError):
            instruments.registration(INSTRUMENTS["organ"], "eleven")

    def test_the_plan_says_which_registration_was_pulled(self):
        self.organ(registration="full")
        said = [d for d in self.plan.decisions if d.kind == "registration"]
        self.assertTrue(said, "the organ changed registration and did not say so")

    def test_an_instrument_without_drawbars_is_left_alone(self):
        with self.assertRaises(ValueError):
            instruments.registration(INSTRUMENTS["piano"], "full")
