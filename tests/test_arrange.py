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
