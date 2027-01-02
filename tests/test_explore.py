"""Exploration pools: each level widens the chord vocabulary, an unknown
level falls back to the diatonic pool, and no exploration changes nothing."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import arrange, band, cli
from humppa import fretboard as fb
from humppa.explore import (
    LEVELS,
    _pool_for_level,
    augmented_sixth_pool,
    borrowed_pool,
    chromatic_mediant_pool,
    neapolitan_pool,
    pool_for,
    secondary_dominants_pool,
    tritone_sub_pool,
)
from humppa.harmony import Chord, chord_pool, merge_pools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TONIC = 0   # C
MODE = "major"


def names(pool):
    return {chord.name() for chord in pool}


class ExplorePoolTest(unittest.TestCase):
    """Each named pool, the level ordering, and the unknown-level fallback."""

    def pool_names(self, builder):
        return names(builder(TONIC, MODE))

    def test_every_pool_is_a_superset_of_the_diatonic_pool(self):
        base = names(chord_pool(TONIC, MODE))
        for builder in (borrowed_pool, chromatic_mediant_pool, neapolitan_pool,
                        augmented_sixth_pool, tritone_sub_pool,
                        secondary_dominants_pool):
            with self.subTest(builder=builder.__name__):
                self.assertTrue(base <= self.pool_names(builder))

    def test_borrowed_pool_adds_parallel_mixture(self):
        got = self.pool_names(borrowed_pool)
        for chord in ("Ab", "Eb", "Fm", "Bb"):
            self.assertIn(chord, got)

    def test_chromatic_mediant_pool_adds_mediants(self):
        got = self.pool_names(chromatic_mediant_pool)
        for chord in ("Ab", "E", "Ebm", "F#dim"):
            self.assertIn(chord, got)

    def test_neapolitan_pool_adds_bII(self):
        got = self.pool_names(neapolitan_pool)
        self.assertIn("C#", got)

    def test_augmented_sixth_pool_adds_italian_and_dominant(self):
        got = self.pool_names(augmented_sixth_pool)
        self.assertIn("Ab7", got)
        self.assertIn("G7", got)

    def test_tritone_sub_pool_adds_sub_and_ninth(self):
        got = self.pool_names(tritone_sub_pool)
        self.assertIn("C#7", got)
        self.assertIn("C#9", got)

    def test_secondary_dominants_pool_adds_v7_of_each_diatonic(self):
        got = self.pool_names(secondary_dominants_pool)
        for chord in ("G7", "A7", "B7", "C7", "D7", "E7", "F#7"):
            self.assertIn(chord, got)

    def test_levels_are_strict_supersets_mild_adventurous_wild(self):
        mild = names(pool_for(TONIC, MODE, "mild"))
        adventurous = names(pool_for(TONIC, MODE, "adventurous"))
        wild = names(pool_for(TONIC, MODE, "wild"))
        self.assertTrue(mild <= adventurous <= wild)
        # each step really adds something
        self.assertLess(len(mild), len(adventurous))
        self.assertLess(len(adventurous), len(wild))

    def test_unknown_level_falls_back_to_diatonic(self):
        self.assertEqual(
            names(pool_for(TONIC, MODE, "bogus")),
            names(chord_pool(TONIC, MODE)),
        )
        self.assertEqual(
            names(pool_for(TONIC, MODE, "")),
            names(chord_pool(TONIC, MODE)),
        )

    def test_minor_mode_still_widens(self):
        minor = names(pool_for(9, "minor", "wild"))
        base = names(chord_pool(9, "minor"))
        self.assertTrue(base <= minor)
        self.assertLess(len(base), len(minor))

    def test_no_exploration_changes_nothing(self):
        # pool_for with no level (off) is the plain diatonic + rock pool.
        self.assertEqual(
            names(pool_for(TONIC, MODE, "off")),
            names(chord_pool(TONIC, MODE)),
        )
        # every level exists in LEVELS
        self.assertEqual(set(LEVELS), {"mild", "adventurous", "wild"})


class MergePoolsTest(unittest.TestCase):
    def test_merge_keeps_first_and_drops_duplicate_names(self):
        first = [Chord(0, ""), Chord(9, "m")]
        second = [Chord(0, ""), Chord(7, "7")]
        merged = merge_pools(first, second)
        self.assertEqual([c.name() for c in merged], ["C", "Am", "G7"])
        self.assertIs(merged[0], first[0])
        self.assertEqual(merge_pools([]), [])

    def test_unknown_level_still_returns_plain_diatonic_pool(self):
        pool, explored = _pool_for_level(TONIC, MODE, "nope")
        self.assertEqual(names(pool), names(chord_pool(TONIC, MODE)))
        self.assertEqual(explored, set())


class ScoringTest(unittest.TestCase):
    """The exploration level changes the scoring, not only the candidate pool."""

    def test_level_changes_the_picked_chords(self):
        # G# then E in C major: the chromatic mediant E major fits the line,
        # but only the higher level's bonus lets it beat the borrowed Fm.
        line = [fb.Note(68, 0, 2, 100), fb.Note(64, 2, 2, 100)]
        mild = arrange.make_plan(line, 96.0, 4.0, 2, tonic=0, mode="major",
                                 explore="mild")
        adventurous = arrange.make_plan(line, 96.0, 4.0, 2, tonic=0, mode="major",
                                        explore="adventurous")
        self.assertEqual([c.name() for c in mild.chords], ["Fm", "Fm"])
        self.assertEqual([c.name() for c in adventurous.chords], ["E", "E"])

    def test_demo_line_gives_different_chords_at_each_level(self):
        line = arrange.melody_of([
            fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in cli.demo_line().tracks[0].notes])
        got = {}
        for level in (None, "mild", "adventurous", "wild"):
            got[level] = [c.name() for c in
                          band.arrange_band(line, 96.0, 4.0, 16, humanise=0.0,
                                            explore=level).plan.chords]
        self.assertNotEqual(got["mild"], got["adventurous"])
        self.assertNotEqual(got["adventurous"], got["wild"])


class DeviceMenuTest(unittest.TestCase):
    def test_the_explore_menu_and_the_script_agree(self):
        """The menu sends the index, so the panel list and band.js must match."""
        with open(os.path.join(ROOT, "device", "band.js")) as handle:
            source = handle.read()
        listed = source.split("const EXPLORES = [", 1)[1].split("];", 1)[0]
        js = [item.strip().strip("'\"") for item in listed.replace("\n", " ").split(",")]
        js = [item for item in js if item]
        spec = importlib.util.spec_from_file_location(
            "make_device", os.path.join(ROOT, "device", "make_device.py"))
        make_device = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_device)
        menu = None
        for box in make_device.patcher()["patcher"]["boxes"]:
            if box["box"]["id"] == "obj-explore":
                menu = [item for item in box["box"]["items"] if item != ","]
        self.assertIsNotNone(menu, "the panel has no explore menu")
        self.assertEqual(js, menu, "the explore menu and band.js disagree")
        self.assertEqual(menu[0], "off", "the menu starts with off")


class CommandLineTest(unittest.TestCase):
    def test_song_takes_explore_and_changes_the_output(self):
        from humppa import song_cli
        with tempfile.TemporaryDirectory() as folder:
            paths = {}
            for level in (None, "mild", "adventurous"):
                path = os.path.join(folder, f"{level}.mid")
                argv = ["--demo", "--out", path]
                if level:
                    argv += ["--explore", level]
                said = io.StringIO()
                with contextlib.redirect_stdout(said):
                    code = song_cli.main(argv)
                self.assertEqual(code, 0, said.getvalue())
                paths[level] = path
            contents = []
            for path in paths.values():
                with open(path, "rb") as handle:
                    contents.append(handle.read())
            self.assertEqual(len(set(contents)), 3,
                             "song --explore did not change the arrangement")

    def test_live_takes_explore_in_both_paths(self):
        from fake_live import FakeLive, free_udp_port

        from humppa import live_cli
        send, reply = free_udp_port(), free_udp_port()
        live = FakeLive(send)
        self.addCleanup(live.stop)
        line = [fb.Note(68, 0.0, 2.0, 100), fb.Note(64, 2.0, 2.0, 100)]
        live.add_track("Voice", {0: {"name": "tune", "length": 8.0,
                                     "notes": [(n.pitch, n.start, n.dur, n.velocity)
                                               for n in line]}})
        for name in ("A", "B", "C", "D"):
            live.add_track(name)

        def press(*extra):
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = live_cli.main(["--from-track", "1", "--to-track", "2",
                                      "--next-slot", "--send-port", str(send),
                                      "--reply-port", str(reply), "--json",
                                      *extra])
            self.assertEqual(code, 0, said.getvalue())
            return json.loads(said.getvalue().strip().splitlines()[-1])

        mild = press("--role", "band", "--explore", "mild")
        adventurous = press("--role", "band", "--explore", "adventurous")
        self.assertEqual(mild["chords"], ["Fm", "Fm"])
        self.assertEqual(adventurous["chords"], ["E", "E"])
        # the single-role path takes the flag too
        single = press("--role", "harmony", "--to-track", "2",
                       "--explore", "adventurous")
        self.assertEqual(single["chords"], ["E", "E"])


if __name__ == "__main__":
    unittest.main()
