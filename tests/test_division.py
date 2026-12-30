"""One chord, divided between the instruments instead of played by all of them.

A bass, a guitar and a piano all playing the root is not harmony, it is the same
note three times, louder. The division pass gives each part its own share of the
chord: the bass keeps the root, and the guitar and the keys take the tones that
are left, in their own registers, without doubling each other.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, cli, division
from humppa import band as bandmod
from humppa import fretboard as fb
from humppa.harmony import Chord


def demo_notes():
    raw = cli.demo_line().tracks[0].notes
    return [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in raw]


def band(line=None, bars=16):
    return bandmod.arrange_band(line or demo_notes(), 96.0, 4.0, bars, humanise=0.0)


# Feel moves each part by a few milliseconds after the checks, so two parts can
# overlap by that much without either of them doubling anything audible. A
# sixteenth at this tempo is about 0.16 beats, so this is well under one.
FLAM = 0.05


def doubled(left, right):
    """The pitch classes the two parts hold together for longer than a flam."""
    shared = set()
    for a in left:
        for b in right:
            if a.pitch % 12 != b.pitch % 12:
                continue
            overlap = min(a.start + a.dur, b.start + b.dur) - max(a.start, b.start)
            if overlap > FLAM:
                shared.add(a.pitch % 12)
    return shared


class NoUnison(unittest.TestCase):
    def test_the_guitar_never_doubles_the_bass(self):
        """The pair he named: the bass owns the bottom, the guitar takes what is left."""
        arranged = band()
        self.assertEqual(doubled(arranged.notes("bass"), arranged.notes("rhythm")),
                         set())

    def test_the_guitar_never_doubles_the_line(self):
        """A guitar playing the note the singer sings is the same doubling."""
        arranged = band()
        self.assertEqual(doubled(arranged.notes("rhythm"),
                                 arrange.melody_of(demo_notes())), set())

    def test_every_bar_still_says_which_chord_it_is(self):
        """Dividing is not thinning: the root and the third survive somewhere."""
        arranged = band()
        parts = {role: arranged.notes(role) for role in ("bass", "rhythm", "harmony")}
        for bar in range(arranged.plan.bars):
            start, end = bar * 4.0, (bar + 1) * 4.0
            chord = arranged.plan.chord_at(start)
            heard = {n.pitch % 12 for notes in parts.values() for n in notes
                     if start <= n.start < end}
            third = next((pc for pc in chord.pcs if pc != chord.root), None)
            if third is not None:
                self.assertIn(third, heard,
                              f"bar {bar + 1} lost {chord.name()}'s third")

    def test_the_bass_keeps_the_root(self):
        """The bass is what says which chord it is, so it does not yield."""
        arranged = band()
        roots = [n for n in arranged.notes("bass") if n.role == "root"]
        self.assertTrue(roots)
        for note in roots:
            self.assertEqual(note.pitch % 12,
                             arranged.plan.chord_at(note.start).root,
                             f"the bass plays {fb.pitch_name(note.pitch)} at "
                             f"{note.start:g} over {arranged.plan.chord_at(note.start).name()}")


class TheShare(unittest.TestCase):
    def test_a_keys_note_moves_onto_a_tone_nobody_else_has(self):
        """The keys keep their count: a keyboard moves, it does not go short."""
        plan = arrange.make_plan(demo_notes(), 96.0, 4.0, 4)
        plan.bands["keys"] = (60, 84)
        space = _Space()
        space.add("bass", [fb.Note(pitch=69, start=0.0, dur=4.0)])   # A4, the root
        keys = [fb.Note(pitch=69, start=0.0, dur=1.0)]               # the same pitch
        out = division.split(keys, _instrument("piano"), space, plan, "keys")
        self.assertEqual(len(out), 1, "the note was dropped instead of moved")
        self.assertNotEqual(out[0].pitch % 12, 9, "the keys still double the root")

    def test_a_board_instrument_loses_the_doubled_note(self):
        """A power chord without its root is still the chord, and still playable."""
        plan = arrange.make_plan(demo_notes(), 96.0, 4.0, 4)
        space = _Space()
        space.add("bass", [fb.Note(pitch=57, start=0.0, dur=4.0)])
        guitar = [fb.Note(pitch=57, start=0.0, dur=1.0, position=5)]
        out = division.split(guitar, _instrument("electric-guitar"), space, plan,
                             "guitar")
        self.assertEqual(out, [])

    def test_a_part_with_nothing_left_to_play_drops_the_note_and_says_so(self):
        """A two-tone chord with both tones taken leaves nothing to move to."""
        plan = arrange.make_plan(demo_notes(), 96.0, 4.0, 1)
        plan.chords[0] = Chord(9, "5")           # A and E, nothing else
        space = _Space()
        space.add("bass", [fb.Note(pitch=57, start=0.0, dur=4.0)])
        space.add("keys", [fb.Note(pitch=64, start=0.0, dur=4.0)])
        out = division.split([fb.Note(pitch=57, start=0.0, dur=1.0)],
                             _instrument("electric-guitar"), space, plan, "guitar")
        self.assertEqual(out, [])

    def test_the_keys_and_the_guitar_keep_the_chord_identifiable(self):
        """Between them, the parts that are not the bass still play the third."""
        arranged = band()
        for bar in range(arranged.plan.bars):
            chord = arranged.plan.chords[bar]
            third = next(pc for pc in chord.pcs if pc != chord.root)
            played = {n.pitch % 12 for role in ("rhythm", "harmony")
                      for n in arranged.notes(role)
                      if bar * 4.0 <= n.start < (bar + 1) * 4.0}
            self.assertIn(third, played, f"bar {bar + 1} has no third above the bass")

    def test_the_division_is_the_same_twice(self):
        first = band().notes("harmony")
        second = band().notes("harmony")
        self.assertEqual([(n.pitch, n.start) for n in first],
                         [(n.pitch, n.start) for n in second])


class ThePowerChordQuestion(unittest.TestCase):
    """Which part yields is still his to decide, so both answers are legal."""

    def test_the_guitar_yields_by_default(self):
        self.assertEqual(division.YIELDS, "guitar")

    def test_either_answer_leaves_no_unison(self):
        original = division.YIELDS
        try:
            for choice in ("guitar", "bass"):
                division.YIELDS = choice
                arranged = band(bars=8)
                parts = {role: arranged.notes(role)
                         for role in ("bass", "rhythm", "harmony")}
                self.assertEqual(doubled(parts["bass"], parts["rhythm"]), set(),
                                 f"{choice}: the bass and the guitar both play the "
                                 f"same pitch class")
                self.assertEqual(doubled(parts["rhythm"],
                                         arrange.melody_of(demo_notes())), set(),
                                 f"{choice}: the guitar doubles the line")
        finally:
            division.YIELDS = original


class TheKeysKeepTheirChord(unittest.TestCase):
    """Moving a note is not worth losing the chord: a triad is three tones."""

    def keys(self):
        return band().notes("harmony")

    def test_no_two_keys_notes_at_one_onset_are_the_same_pitch(self):
        """Two keys notes on one pitch at one moment is one note played twice."""
        onsets = {}
        for n in self.keys():
            onsets.setdefault(round(n.start, 4), []).append(n.pitch)
        doubled = {start: sorted(pitches) for start, pitches in onsets.items()
                   if len(pitches) != len(set(pitches))}
        self.assertEqual(doubled, {}, f"the keys play one pitch twice at {sorted(doubled)}")

    def test_no_onset_collapses_onto_one_pitch_class(self):
        """The base voicing never holds one class at an onset; moving must not make it."""
        onsets = {}
        for n in self.keys():
            onsets.setdefault(round(n.start, 4), []).append(n.pitch % 12)
        collapsed = {start: classes for start, classes in onsets.items()
                     if len(classes) > 1 and len(set(classes)) == 1}
        self.assertEqual(collapsed, {},
                         f"the keys' chord collapses onto one pitch class at {sorted(collapsed)}")

    def test_the_keys_never_double_themselves(self):
        """Two keys notes at the same pitch, overlapping in time, is a unison."""
        keys = self.keys()
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                if a.pitch != b.pitch:
                    continue
                overlap = min(a.start + a.dur, b.start + b.dur) - max(a.start, b.start)
                self.assertLessEqual(
                    overlap, FLAM,
                    f"the keys hold {fb.pitch_name(a.pitch)} twice at {a.start} and {b.start}")


class TheOtherAnswerTakesTheFifth(unittest.TestCase):
    """`YIELDS = "bass"` says the bass takes the fifth, so it has to play one."""

    def setUp(self):
        self.original = division.YIELDS
        division.YIELDS = "bass"

    def tearDown(self):
        division.YIELDS = self.original

    def test_the_bass_keeps_playing(self):
        arranged = band()
        bass = arranged.notes("bass")
        self.assertEqual(len(bass), 63, "the bass moved, so it should have lost nothing")
        for bar in range(arranged.plan.bars):
            in_bar = [n for n in bass if bar * 4.0 <= n.start < (bar + 1) * 4.0]
            self.assertTrue(in_bar, f"bar {bar + 1} has no bass at all")

    def test_the_bass_takes_the_fifth_where_the_guitar_holds_the_root(self):
        arranged = band()
        for n in arranged.notes("bass"):
            root = arranged.plan.chord_at(n.start).root
            guitar = {g.pitch % 12 for g in arranged.notes("rhythm")
                      if min(g.start + g.dur, n.start + n.dur)
                      - max(g.start, n.start) > FLAM}
            if root not in guitar:
                continue
            self.assertNotEqual(n.pitch % 12, root,
                                f"the bass plays the root at {n.start} while the guitar has it")


class NothingSurvivesDoubled(unittest.TestCase):
    """Every pair of pitched parts, not only the two the first tests happened to cover.

    What a doubling is depends on the part, which is the whole point of the pass:
    the bass and the guitar are one class at a time, so they divide by class, and
    the keys comp, so they move only off a note played at the very same pitch. A
    keys chord above a bass root an octave down is a band, not mud, and the tests
    below say which of the two each pair is held to.
    """

    def parts(self):
        arranged = band()
        return {"bass": arranged.notes("bass"),
                "guitar": arranged.notes("rhythm"),
                "keys": arranged.notes("harmony"),
                "line": arrange.melody_of(demo_notes())}

    def test_no_two_parts_play_the_same_pitch(self):
        parts = self.parts()
        names = list(parts)
        for i, left in enumerate(names):
            for right in names[i + 1:]:
                for a in parts[left]:
                    for b in parts[right]:
                        if a.pitch != b.pitch:
                            continue
                        overlap = min(a.start + a.dur, b.start + b.dur) - max(a.start, b.start)
                        self.assertLessEqual(
                            overlap, FLAM,
                            f"{left} and {right} both play {fb.pitch_name(a.pitch)} "
                            f"at {a.start:g}")

    def test_the_bass_and_the_guitar_share_no_class(self):
        """Both are one class at a time, so the guitar moves off the bass's root."""
        parts = self.parts()
        self.assertEqual(doubled(parts["bass"], parts["guitar"]), set(),
                         "the bass and the guitar both play one pitch class")


class TheBarKeepsItsRoot(unittest.TestCase):
    def test_every_bar_has_the_root_in_the_band(self):
        """The melody is not the band: a root only the line plays is a missing root."""
        arranged = band()
        for bar in range(arranged.plan.bars):
            chord = arranged.plan.chords[bar]
            played = {n.pitch % 12 for role in ("bass", "rhythm", "harmony")
                      for n in arranged.notes(role)
                      if bar * 4.0 <= n.start < (bar + 1) * 4.0}
            self.assertIn(chord.root, played, f"bar {bar + 1} has no root in the band")


class _Space:
    """The smallest thing division needs: what is already sounding."""

    def __init__(self):
        self.notes = {}

    def add(self, name, notes):
        self.notes[name] = list(notes)

    def sounding(self, start, dur):
        return [(name, note.pitch) for name, notes in self.notes.items()
                for note in notes if note.start < start + dur and start < note.start + note.dur]


def _instrument(slug):
    from humppa.instruments import INSTRUMENTS
    return INSTRUMENTS[slug]


if __name__ == "__main__":
    unittest.main()
