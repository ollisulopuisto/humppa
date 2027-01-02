import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli


class Arrangement(unittest.TestCase):
    def test_the_demo_band_is_playable_and_nobody_fights(self):
        import importlib.util
        out = tempfile.mkdtemp()
        plan = os.path.join(out, "plan.md")
        argv = ["--demo", "--llm", "off", "--out", os.path.join(out, "b.mid"),
                "--plan-md", plan, "--tab", os.path.join(out, "b.tab")]
        if importlib.util.find_spec("matplotlib") is not None:
            argv += ["--png", os.path.join(out, "b.png")]
        code = cli.main(argv)
        self.assertEqual(code, 0)
        with open(plan) as handle:
            sheet = handle.read()
        self.assertIn("bass: every note playable", sheet)
        self.assertIn("guitar: every note playable", sheet)
        self.assertIn("keys: every note playable", sheet)
        self.assertIn("no clashes found", sheet)
        self.assertTrue(os.path.getsize(os.path.join(out, "b.mid")) > 200)


if __name__ == "__main__":
    unittest.main()


class MeterTest(unittest.TestCase):
    """A bar of three beats is three beats, not four with the last one hanging."""

    def line(self):
        from humppa import fretboard as fb
        return [fb.Note(pitch=p, start=i * 1.5, dur=1.0, velocity=96)
                for i, p in enumerate([57, 60, 59, 57, 52, 53, 57, 60,
                                       62, 60, 57, 55, 57, 52, 52, 52])]

    def test_no_part_plays_past_the_end_of_the_piece(self):
        from humppa import arrange, instruments
        for bar_len in (3.0, 5.0):
            for role, slug in (("bass", "electric-bass"), ("rhythm", "electric-guitar"),
                               ("harmony", "piano"), ("melody", "brass"),
                               ("drums", "drum-kit")):
                plan, part, _, _, _ = arrange.arrange_for_role(
                    self.line(), 96.0, bar_len, 8, role, instruments.INSTRUMENTS[slug])
                limit = plan.bars * plan.bar_len
                for note in part.notes:
                    self.assertLess(note.start, limit,
                                    f"{role} in {bar_len}/4 starts at {note.start}, "
                                    f"past the {limit} the piece lasts")
                    self.assertLessEqual(round(note.start + note.dur, 6), limit,
                                         f"{role} in {bar_len}/4 rings past the end")


class HarmonyAndBassRulesTest(unittest.TestCase):
    def test_diminished_chord_bass_uses_diminished_fifth(self):
        import random

        from humppa import harmony, parts, space, styles
        from humppa.cli import Chooser
        from humppa.plan import Plan, Section
        plan = Plan(bpm=120.0, bar_len=4.0, bars=1, tonic=0, mode="major",
                    sections=[Section("A", 0, 1, 0.85)],
                    chords=[harmony.Chord(4, "dim")])
        part, _ = parts.bass_part(plan, Chooser(None, 0), random.Random(1),
                                  space.Space(), styles.style_for("electric-bass", "driving"))
        fifths = [n.pitch % 12 for n in part.notes if n.role == "fifth"]
        self.assertTrue(fifths, "driving bass should play fifths")
        self.assertTrue(all(pc == 10 for pc in fifths),
                        f"Edim bass fifth should be Bb (10), got {fifths}")

    def test_empty_bar_does_not_pick_alphabetically_first_chord(self):
        from humppa import harmony, smf
        line = [smf.RawNote(60, 0.0, 2.0, 96, 0)]
        chords = harmony.harmonise(line, tonic=0, mode="major", bars=2, bar_len=4.0)
        # Bar 2 has no melody notes; in C major it must not fall back to Ab/Am
        # purely by alphabet — keep the previous chord or tonic.
        self.assertEqual(chords[1][0][0].name(), chords[0][0][0].name())


class BarIndex(unittest.TestCase):
    def test_the_bar_index_files_notes_the_way_the_bar_test_does(self):
        from humppa import arrange, smf
        bar_len = 4.0
        bars = 4
        # starts that sit on, just inside and just outside a bar line
        starts = [0.0, 3.9999995, 4.0, 7.999999, 8.0, 11.9999995, 12.0,
                  -0.0000005, 15.9999995, 16.0, 16.5, 13.2]
        notes = [smf.RawNote(60 + i, start, 1.0, 96, 0)
                 for i, start in enumerate(starts)]

        got = arrange._by_bar(notes, bars, bar_len)

        for bar in range(bars):
            start = bar * bar_len
            want = [n for n in notes
                    if start - 1e-6 <= n.start < start + bar_len - 1e-6]
            self.assertEqual([n.pitch for n in got[bar]],
                             [n.pitch for n in want],
                             f"bar {bar}")

    def _second_chord_for(self, note_start):
        from humppa import arrange, harmony, smf
        from humppa.plan import Plan, Section
        plan = Plan(bpm=120.0, bar_len=4.0, bars=2, tonic=0, mode="major",
                    sections=[Section("A", 0, 2, 0.85)],
                    chords=[harmony.Chord(0, "maj"), harmony.Chord(2, "min")])
        # Bb is a step over the A7 the preparation would put in the second half.
        line = [smf.RawNote(70, note_start, 0.5, 96, 0)]
        arrange.add_second_chords(plan, line)
        return plan.halves[0]

    def test_the_second_chord_pass_reads_only_the_second_half_of_the_bar(self):
        self.assertIsNotNone(self._second_chord_for(0.5),
                             "a note in the first half must not stop the second chord")
        self.assertIsNone(self._second_chord_for(2.5),
                          "a note a step over the new root in the second half must")


class PlanCacheTest(unittest.TestCase):
    def test_cached_plan_does_not_share_mutable_state(self):
        from humppa import arrange
        from humppa import fretboard as fb
        line = [fb.Note(pitch=60 + (i % 4), start=float(i), dur=0.75, velocity=96)
                for i in range(16)]
        first = arrange.make_plan(line, 120.0, 4.0, 4)
        first_sections = [(s.name, s.energy, s.driver) for s in first.sections]
        first_chords = list(first.chords)
        first_halves = list(first.halves)
        first_decisions = list(first.decisions)

        first.sections[0].energy = 0.01
        first.sections[0].driver = "keys"
        first.chords.clear()
        first.halves.clear()
        first.decisions.clear()

        second = arrange.make_plan(line, 120.0, 4.0, 4)
        self.assertEqual([(s.name, s.energy, s.driver) for s in second.sections],
                         first_sections)
        self.assertEqual(second.chords, first_chords)
        self.assertEqual(second.halves, first_halves)
        self.assertEqual(second.decisions, first_decisions)

    def test_velocity_change_invalidates_plan_cache(self):
        from humppa import arrange
        from humppa import fretboard as fb
        quiet = [fb.Note(pitch=60, start=float(i), dur=0.5, velocity=30)
                 for i in range(32)]
        loud_second = [
            fb.Note(pitch=60, start=float(i), dur=0.5,
                    velocity=30 if i < 16 else 120)
            for i in range(32)
        ]
        p1 = arrange.make_plan(quiet, 120.0, 4.0, 8)
        p2 = arrange.make_plan(loud_second, 120.0, 4.0, 8)
        self.assertNotEqual([s.energy for s in p1.sections],
                            [s.energy for s in p2.sections])
