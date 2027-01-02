"""The bass slides when asked, where a finger could do it, and not otherwise."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from itertools import pairwise

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))

from lines import LINES

from humppa import arrange, band, cli, slides, smf, techniques
from humppa import fretboard as fb
from humppa.instruments import INSTRUMENTS

BPM = 96.0


def on(string, fret, start, dur, position=None, board=fb.BASS):
    position = position or max(1, fret)
    return fb.Note(pitch=board.tuning[string] + fret, start=start, dur=dur,
                   string=string, fret=fret, position=position,
                   finger=board.finger_for(fret, position), velocity=84)


def slid(notes, bpm=BPM):
    return [t for t in techniques.annotate(slides.add(notes, fb.BASS, bpm), bpm)
            if t.kind == "slide"]


def pair(**changes):
    """A rest to get there, then two frets up one string with no gap."""
    return [on(1, 5, 2.0, 1.0), replace(on(1, 7, 3.0, 1.0, position=5), **changes)]


class WhereItSlides(unittest.TestCase):
    def test_two_touching_notes_on_one_string_become_a_slide(self):
        self.assertEqual([(t.start, t.pitch) for t in slid(pair())], [(3.0, 40)])

    def test_the_finger_that_lands_is_the_finger_that_leaves(self):
        first, second = slides.add(pair(), fb.BASS, BPM)
        self.assertEqual(first.finger, second.finger)
        self.assertEqual(first.position + first.finger - 1, first.fret)

    def test_only_the_length_and_the_hand_change(self):
        before = pair()
        first, second = slides.add(before, fb.BASS, BPM)
        self.assertEqual(second, before[1])
        self.assertEqual((first.pitch, first.start, first.string, first.fret, first.velocity),
                         (before[0].pitch, before[0].start, 1, 5, 84))
        self.assertAlmostEqual(first.end, 3.0 + slides.OVERLAP)

    def test_it_is_not_a_habit(self):
        run = [replace(note, start=note.start + bar * 4.0)
               for bar in range(8) for note in pair()]
        starts = [t.start for t in slid(run)]
        self.assertEqual(len(starts), 4)
        for earlier, later in pairwise(starts):
            self.assertGreaterEqual(later - earlier, slides.SPACING - slides.TOUCH)


class WhereItDoesNot(unittest.TestCase):
    def test_these_are_two_notes(self):
        cases = {
            "another string": [on(1, 5, 2.0, 1.0), on(2, 7, 3.0, 1.0)],
            "the same fret": [on(1, 5, 2.0, 1.0), on(1, 5, 3.0, 1.0)],
            "from an open string": [on(1, 0, 2.0, 1.0), on(1, 2, 3.0, 1.0)],
            "to an open string": [on(1, 2, 2.0, 1.0), on(1, 0, 3.0, 1.0)],
            "a rest between": [on(1, 5, 2.0, 0.5), on(1, 7, 3.0, 1.0)],
            "a leap": [on(1, 2, 2.0, 1.0), on(1, 12, 3.0, 1.0)],
            "another note ringing": [on(2, 5, 1.0, 4.0), *pair()],
            "no placement": [fb.Note(pitch=40, start=2.0, dur=1.0),
                             fb.Note(pitch=42, start=3.0, dur=1.0)],
        }
        for name, notes in cases.items():
            with self.subTest(name):
                self.assertEqual(slides.add(notes, fb.BASS, BPM),
                                 sorted(notes, key=lambda n: n.start))

    def test_a_hand_that_has_to_be_elsewhere_does_not_slide(self):
        """Index to little finger, with the hand held in place before and after."""
        held = [on(2, 9, 0.0, 2.0, position=9), on(1, 9, 2.0, 1.0, position=9),
                on(1, 12, 3.0, 1.0, position=9), on(2, 9, 4.0, 1.0, position=9)]
        self.assertEqual(slid(held), [])
        for name, at in {"time before": 0, "time after": 2}.items():
            with self.subTest(name):
                rested = [*held]
                rested[at] = replace(held[at], dur=held[at].dur / 2)
                self.assertEqual(len(slid(rested)), 1)

    def test_an_empty_part_and_a_single_note(self):
        self.assertEqual(slides.add([], fb.BASS, BPM), [])
        self.assertEqual(slides.add(pair()[:1], fb.BASS, BPM), pair()[:1])


class InTheBand(unittest.TestCase):
    def render(self, line, take=0, **options):
        return band.arrange_band(list(line.notes), line.bpm, line.bar_len, line.bars,
                                 metre=line.signature, take=take, **options)

    def test_the_slides_survive_the_feel_and_only_the_bass_changes(self):
        heard = 0
        for line in LINES:
            with self.subTest(line.name):
                plain, asked = self.render(line), self.render(line, bass_slides=True)
                for role in plain.parts:
                    if role != "bass":
                        self.assertEqual(asked.notes(role), plain.notes(role))
                self.assertEqual([(n.pitch, n.start) for n in asked.notes("bass")],
                                 [(n.pitch, n.start) for n in plain.notes("bass")])
                before, after = (
                    sum(t.kind == "slide" for t in techniques.annotate(b.notes("bass"), line.bpm))
                    for b in (plain, asked))
                self.assertEqual(before, 0)
                heard += bool(after)
        self.assertGreater(heard, len(LINES) // 2)

    def test_one_part_at_a_time_slides_too(self):
        line = LINES[0]
        for asked in (False, True):
            _plan, part, problems, _findings, _style = arrange.arrange_for_role(
                list(line.notes), line.bpm, line.bar_len, line.bars, "bass",
                INSTRUMENTS["electric-bass"], bass_slides=asked)
            kinds = [t.kind for t in techniques.annotate(part.notes, line.bpm)]
            self.assertEqual("slide" in kinds, asked)
            self.assertEqual(problems, [])


class OnTheCommandLine(unittest.TestCase):
    def run_demo(self, *flags):
        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, "band.mid")
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                self.assertEqual(cli.main(["--demo", "--out", out, *flags]), 0)
            with open(out, "rb") as handle:
                return handle.read(), smf.read(out), said.getvalue()

    def test_a_slide_reaches_the_file_with_its_control(self):
        raw, midi, said = self.run_demo("--slides", "--controls", "modo-bass-2")
        bass = next(t for t in midi.tracks if t.name == "Bass")
        notes = sorted(bass.notes, key=lambda n: n.start)
        self.assertTrue(any(0 < a.start + a.dur - b.start < 0.1 for a, b in pairwise(notes)))
        self.assertIn(bytes([0xB0, 65, 127]), raw)
        self.assertRegex(said, r"bass +\d+ notes  playable")

    def test_nothing_changes_unless_asked(self):
        raw, _midi, _said = self.run_demo("--controls", "modo-bass-2")
        self.assertNotIn(bytes([0xB0, 65, 127]), raw)


if __name__ == "__main__":
    unittest.main()
