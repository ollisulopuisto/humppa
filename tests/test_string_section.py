"""The string section: a violin and a viola on the cello's bowed machinery.

A Design for Life's strings are two held lines swelling over the band with the
cello moving underneath them, and they sit outside the sung line's register
rather than on top of it. humppa had one bowed pad called "string section": a
chord, one instrument, one velocity. That is a patch, not a section.

So a section is three players. The cello is the instrument that already exists;
the violin and the viola are the same bowed machinery on their own boards, and
the writer stacks them: cello at the bottom, viola under the melody, violin over
it, swelling bar by bar into the section where the arrangement lifts.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, physics, section, styles
from humppa import fretboard as fb
from humppa.instruments import INSTRUMENTS
from humppa.space import Space

BARS = 8


def line(bars=BARS):
    """Four quiet bars, then four loud ones: the lift the section swells into."""
    return [fb.Note(pitch=64 + (step % 4) * 2,
                    start=bar * 4.0 + step * (0.5 if bar >= bars // 2 else 1.0),
                    dur=0.4, velocity=112 if bar >= bars // 2 else 84)
            for bar in range(bars)
            for step in range(8 if bar >= bars // 2 else 4)]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.line = line()
        self.plan = arrange.make_plan(self.line, 96.0, 4.0, BARS)
        self.style = styles.style_for("strings", "swell")
        self.space = Space()
        self.space.add("line", self.line)
        self.voices = section.write(self.plan, self.space, self.style, self.line)
        self.lift = min(bar for bar in range(BARS)
                        if self.plan.section_of(bar).energy >= section.LOUD)

    def onsets(self, name):
        return sorted({round(n.start, 3) for n in self.voices[name]})

    def in_bar(self, name, bar):
        return [n for n in self.voices[name]
                if bar * 4.0 - 1e-6 <= n.start < (bar + 1) * 4.0 - 1e-6]

    def mean_velocity(self, name, bar):
        notes = self.in_bar(name, bar)
        return sum(n.velocity for n in notes) / len(notes)


class ThreePlayers(Fixture):
    def test_the_section_is_a_cello_a_viola_and_a_violin(self):
        self.assertEqual(tuple(self.voices), section.VOICES)
        for name in section.VOICES:
            self.assertTrue(self.voices[name], f"the {name} wrote nothing")

    def test_the_cello_is_under_the_viola_and_the_viola_under_the_violin(self):
        """Three players, three registers: the section is not one chord."""
        for start in self.onsets("cello"):
            cello = [n.pitch for n in self.voices["cello"] if round(n.start, 3) == start]
            viola = [n.pitch for n in self.voices["viola"] if round(n.start, 3) == start]
            violin = [n.pitch for n in self.voices["violin"] if round(n.start, 3) == start]
            if viola:
                self.assertLess(max(cello), min(viola),
                                f"beat {start:g}: the viola is not above the cello")
            if violin:
                self.assertLess(max(viola), min(violin),
                                f"beat {start:g}: the violin is not above the viola")

    def test_each_voice_plays_inside_its_own_instrument(self):
        for name in section.VOICES:
            member = section.MEMBERS[name]
            for note in self.voices[name]:
                self.assertTrue(member.fits(note.pitch),
                                f"the {name} plays {fb.pitch_name(note.pitch)}, "
                                f"outside {member.lo}-{member.hi}")


class ClearOfTheMelody(Fixture):
    def test_no_voice_sits_on_the_sung_line(self):
        for name in section.VOICES:
            for note in self.voices[name]:
                for melody in self.line:
                    if melody.start < note.start + note.dur and note.start < melody.end:
                        self.assertGreaterEqual(
                            abs(note.pitch - melody.pitch), section.CLEAR,
                            f"the {name} plays {fb.pitch_name(note.pitch)} while the "
                            f"line sings {fb.pitch_name(melody.pitch)}")

    def test_the_violin_is_above_the_line_and_the_lower_voices_are_below_it(self):
        for bar in range(BARS):
            sung = [n.pitch for n in self.line
                    if bar * 4.0 - 1e-6 <= n.start < (bar + 1) * 4.0 - 1e-6]
            if not sung:
                continue
            for note in self.in_bar("violin", bar):
                self.assertGreater(note.pitch, max(sung))
            for name in ("viola", "cello"):
                for note in self.in_bar(name, bar):
                    self.assertLess(note.pitch, min(sung))


class Swelling(Fixture):
    def test_the_section_grows_across_the_quiet_bars(self):
        """The swell is the dynamics arriving at the lift, not one velocity."""
        first = self.mean_velocity("viola", 0)
        last_quiet = self.mean_velocity("viola", self.lift - 1)
        at_lift = self.mean_velocity("viola", self.lift)
        self.assertLess(first, last_quiet)
        self.assertLessEqual(last_quiet, at_lift)

    def test_the_violin_enters_where_the_arrangement_lifts(self):
        before = [n for n in self.voices["violin"] if n.start < self.lift * 4.0]
        self.assertEqual(before, [], "the violin plays before the lift")

    def test_the_plan_says_when_the_violin_came_in_and_how_it_swelled(self):
        said = [d for d in self.plan.decisions if d.kind == "strings"]
        self.assertTrue(any("violin" in d.where for d in said),
                        "the violin entered and the plan did not say so")
        self.assertTrue(any("swell" in d.where for d in said),
                        "the section swelled and the plan did not say so")


class Bowed(Fixture):
    def test_every_voice_obeys_its_own_bow(self):
        for name in section.VOICES:
            problems = physics.check(self.voices[name], section.MEMBERS[name], 96.0)
            self.assertEqual(problems, [], f"the {name}: {problems[:3]}")

    def test_the_cello_moves_under_the_held_chords(self):
        """The violin and the viola hold; the cello is the one that walks."""
        bar = self.lift
        cello = {n.pitch for n in self.in_bar("cello", bar)}
        self.assertGreaterEqual(len(cello), 2, "the cello holds one note all bar")


class Arranged(unittest.TestCase):
    def setUp(self):
        self.line = line()
        self.plan, self.part, self.problems, self.findings, self.style = (
            arrange.arrange_for_role(self.line, 96.0, 4.0, BARS, "harmony",
                                     INSTRUMENTS["strings"], seed=7))

    def test_the_arranged_section_is_playable(self):
        self.assertEqual(self.problems, [])

    def test_the_arranged_section_does_not_compete_with_the_line(self):
        self.assertEqual([f.render() for f in self.findings], [])

    def test_the_notes_are_placed_on_their_own_boards(self):
        self.assertTrue(self.part.notes)
        for note in self.part.notes:
            self.assertGreaterEqual(note.fret, 0,
                                    f"beat {note.start:g}: {fb.pitch_name(note.pitch)} "
                                    f"was never placed on a board")

    def test_the_section_is_one_track_of_three_players(self):
        starts = {}
        for note in self.part.notes:
            # feel moves each note by a few milliseconds after the checks, so a
            # chord is grouped by the sixteenth it lands in, not by exact time
            starts.setdefault(round(note.start * 4), []).append(note.pitch)
        self.assertTrue(all(len(pitches) <= 3 for pitches in starts.values()),
                        "more than one player per voice at an onset")
        self.assertTrue(any(len(pitches) == 3 for pitches in starts.values()),
                        "the section never sounds as three players")

    def test_waltz_pad_and_swell_have_zero_fingerboard_problems(self):
        waltz = [fb.Note(pitch=64 + (i % 4) * 2, start=float(i), dur=0.75, velocity=96)
                 for i in range(24)]
        for st in ("pad", "swell"):
            _plan, _part, probs, _finds, _style = arrange.arrange_for_role(
                waltz, 96.0, 3.0, 8, "harmony", INSTRUMENTS["strings"], style=st)
            self.assertEqual(probs, [], f"waltz strings:{st}: {probs[:3]}")

    def test_swell_spans_a_wide_velocity_range(self):
        voices = section.write(self.plan, Space(), styles.style_for("strings", "pad"),
                               self.line)
        vels = [n.velocity for n in voices["viola"]]
        self.assertGreaterEqual(max(vels) - min(vels), 30, f"narrow swell: {vels}")
