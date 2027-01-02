"""Squareness numbers: each catches the thing it is named for."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))

import squareness
from lines import LINES

from humppa import band
from humppa import fretboard as fb

ROOT = Path(__file__).resolve().parent.parent


def note(pitch, start, dur=0.5, velocity=96):
    return [pitch, start, dur, velocity]


def render(parts):
    return {"line": [], "parts": parts}


class MetricTest(unittest.TestCase):
    def test_repetition_counts_repeated_bar_rhythms(self):
        repeated = render({"bass": [note(40, bar * 4 + beat)
                                    for bar in range(4)
                                    for beat in (0, 1, 2, 3)]})
        varied = render({"bass": [
            note(40, 0), note(40, 1), note(40, 2), note(40, 3),
            note(40, 4), note(40, 5.5), note(40, 7),
            note(40, 8), note(40, 9), note(40, 10.5), note(40, 11),
            note(40, 12.25), note(40, 13), note(40, 14), note(40, 15),
        ]})
        self.assertEqual(squareness.measure(repeated, 4, 4.0)["repetition"], 1.0)
        self.assertLess(squareness.measure(varied, 4, 4.0)["repetition"], 1.0)

    def test_human_timing_jitter_does_not_hide_repetition(self):
        repeated = render({"bass": [
            note(40, 0.0), note(40, 1.0), note(40, 2.0), note(40, 3.0),
            note(40, 4.02), note(40, 4.99), note(40, 6.01), note(40, 7.0),
        ]})
        self.assertEqual(squareness.measure(repeated, 2, 4.0)["repetition"], 1.0)

    def test_syncopation_reads_offbeat_onsets(self):
        on_beat = render({"bass": [note(40, beat) for beat in range(4)]})
        off_beat = render({"bass": [note(40, beat + 0.5) for beat in range(4)]})
        sixteenth = render({"bass": [note(40, beat + 0.25) for beat in range(4)]})
        self.assertEqual(squareness.measure(on_beat, 1, 4.0)["syncopation"], 0.0)
        self.assertEqual(squareness.measure(off_beat, 1, 4.0)["syncopation"], 1.0)
        self.assertEqual(squareness.measure(sixteenth, 1, 4.0)["syncopation"], 0.5)

    def test_density_contour_is_flat_when_every_bar_has_the_same_notes(self):
        flat = render({"bass": [note(40, bar * 4) for bar in range(4)]})
        varied = render({"bass": [
            note(40, 0), note(40, 4), note(40, 8),
            note(40, 12), note(40, 12.5), note(40, 13), note(40, 13.5),
        ]})
        self.assertEqual(squareness.measure(flat, 4, 4.0)["density_contour"], 0.0)
        self.assertGreater(squareness.measure(varied, 4, 4.0)["density_contour"], 0.0)

    def test_register_contour_ignores_drums_and_moves_with_pitch(self):
        flat = render({"bass": [note(40, bar * 4) for bar in range(4)],
                       "drums": [note(36, bar * 4) for bar in range(4)]})
        moving = render({"bass": [
            note(40, 0), note(43, 4), note(47, 8), note(52, 12)]})
        self.assertEqual(squareness.measure(flat, 4, 4.0)["register_contour"], 0.0)
        self.assertGreater(squareness.measure(moving, 4, 4.0)["register_contour"], 0.0)

    def test_distinct_fills_counts_different_phrase_end_drums(self):
        same = render({"drums": [
            note(38, 12), note(42, 12.5), note(38, 13), note(42, 13.5),
            note(38, 28), note(42, 28.5), note(38, 29), note(42, 29.5),
        ]})
        different = render({"drums": [
            note(38, 12), note(42, 12.5), note(38, 13), note(42, 13.5),
            note(36, 28), note(38, 28.5), note(38, 29), note(42, 29.25),
            note(47, 29.5), note(38, 29.75),
        ]})
        self.assertEqual(squareness.measure(same, 8, 4.0)["distinct_fills"], 1)
        self.assertEqual(squareness.measure(different, 8, 4.0)["distinct_fills"], 2)
        self.assertEqual(squareness.measure(render({}), 8, 4.0)["distinct_fills"], 0)

    def test_input_line_is_not_counted_as_a_band_part(self):
        line_only = {"line": [note(60, 0), note(60, 1)], "parts": {}}
        self.assertEqual(squareness.measure(line_only, 1, 4.0), {
            "repetition": 0.0, "syncopation": 0.0, "density_contour": 0.0,
            "register_contour": 0.0, "distinct_fills": 0,
        })


class IntegrationTest(unittest.TestCase):
    def test_measure_band_matches_the_render_measure(self):
        line = [fb.Note(pitch=60 + (i % 4) * 2, start=float(i), dur=0.5)
                for i in range(16)]
        played = band.arrange_band(line, 120.0, 4.0, 4)
        self.assertEqual(
            squareness.measure_band(played, 4, 4.0),
            squareness.measure(squareness.render_of_band(played), 4, 4.0))

    def test_cli_writes_json(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "metrics.json"
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = squareness.main([
                    str(ROOT), "--line", "slow-ballad", "--out", str(out)])
            self.assertEqual(code, 0)
            data = json.loads(out.read_text())
        metrics = data[str(ROOT)]["slow-ballad"]
        self.assertEqual(set(metrics), {
            "repetition", "syncopation", "density_contour",
            "register_contour", "distinct_fills"})
        self.assertGreaterEqual(metrics["repetition"], 0.0)
        self.assertLessEqual(metrics["repetition"], 1.0)
        self.assertIn("slow-ballad", said.getvalue())

    def test_unknown_line_is_an_error(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = squareness.main(["--line", "nope"])
        self.assertEqual(code, 2)
        self.assertIn("unknown line", said.getvalue())


class BaselineTest(unittest.TestCase):
    def test_the_recorded_baseline_from_main_covers_every_line(self):
        baseline = json.loads((ROOT / "bench" / "baseline.json").read_text())
        self.assertEqual(set(baseline), {"main"})
        metrics = baseline["main"]
        self.assertEqual(set(metrics), {line.name for line in LINES})
        keys = {"repetition", "syncopation", "density_contour",
                "register_contour", "distinct_fills"}
        for name, row in metrics.items():
            self.assertEqual(set(row), keys, name)
            self.assertGreaterEqual(row["repetition"], 0.0, name)
            self.assertLessEqual(row["repetition"], 1.0, name)
            self.assertGreaterEqual(row["syncopation"], 0.0, name)
            self.assertLessEqual(row["syncopation"], 1.0, name)
            self.assertGreaterEqual(row["density_contour"], 0.0, name)
            self.assertGreaterEqual(row["register_contour"], 0.0, name)
            self.assertGreaterEqual(row["distinct_fills"], 0, name)


if __name__ == "__main__":
    unittest.main()
