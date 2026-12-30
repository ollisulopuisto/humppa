"""Drum maps: the part is written in roles, the map decides the notes.

A drum part written in GM numbers plays the wrong kit the moment the generator
changes: the same kick is 36 in GM, something else in a sample pack, something
else again on a hardware machine. These tests hold the roles to the map, the map
to plain data, and the pad-name matching to the names a rack actually shows.
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, drummap, parts
from humppa.harmony import Chord
from humppa.plan import Plan, build_sections
from humppa.styles import style_for


def drum_part(drum_map=None):
    plan = Plan(bpm=96.0, bar_len=4.0, bars=8, tonic=9, mode="minor",
                sections=build_sections(8), chords=[Chord(9, "m")] * 8)
    return parts.drums_part(plan, style_for("drum-kit", None), drum_map or drummap.GM)


class MapTest(unittest.TestCase):
    def test_the_default_is_gm_and_covers_every_role(self):
        self.assertIs(drummap.load("gm"), drummap.GM)
        for role in drummap.ROLES:
            self.assertIn(role, drummap.GM.roles, role)
        self.assertEqual(drummap.GM.missing(), [])

    def test_an_unknown_role_falls_back_rather_than_crashing(self):
        self.assertEqual(drummap.GM.note_for("cowbell"), drummap.GM_ROLES["kick"])

    def test_a_map_moves_the_whole_kit_and_changes_nothing_else(self):
        shifted = drummap.DrumMap("up an octave",
                                  {role: note + 12 for role, note in drummap.GM_ROLES.items()},
                                  "a test kit")
        gm_part = drum_part()
        up_part = drum_part(shifted)
        self.assertEqual(len(gm_part.notes), len(up_part.notes))
        for before, after in zip(gm_part.notes, up_part.notes, strict=False):
            self.assertEqual(after.pitch, before.pitch + 12)
            self.assertEqual((after.start, after.dur), (before.start, before.dur))

    def test_a_map_saves_and_loads_as_plain_data(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "my kit.json")
        mine = drummap.DrumMap("my kit", {**drummap.GM_ROLES, "kick": 40},
                               "a kick on 40")
        drummap.save(mine, path)
        with open(path) as handle:
            written = json.load(handle)
        self.assertEqual(written["roles"]["kick"], 40)
        loaded = drummap.load(path)
        self.assertEqual(loaded.name, "my kit")
        self.assertEqual(loaded.note_for("kick"), 40)
        self.assertEqual(loaded.note_for("snare"), drummap.GM_ROLES["snare"])

    def test_a_map_with_no_roles_is_refused(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "empty.json")
        with open(path, "w") as handle:
            json.dump({"name": "empty", "roles": {}}, handle)
        with self.assertRaises(ValueError):
            drummap.load(path)


    def test_a_note_outside_the_midi_range_is_refused(self):
        """The writer masks to seven bits: 200 would play as 72 and say nothing."""
        folder = tempfile.mkdtemp()
        for bad in (200, -1, "kick"):
            path = os.path.join(folder, "bad.json")
            with open(path, "w") as handle:
                json.dump({"name": "bad", "roles": {"kick": bad}}, handle)
            with self.assertRaises(ValueError, msg=str(bad)) as caught:
                drummap.load(path)
            self.assertIn("kick", str(caught.exception))

    def test_the_edges_of_the_range_are_allowed(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "edges.json")
        with open(path, "w") as handle:
            json.dump({"name": "edges", "roles": {"kick": 0, "snare": 127}}, handle)
        loaded = drummap.load(path)
        self.assertEqual(loaded.note_for("kick"), 0)
        self.assertEqual(loaded.note_for("snare"), 127)


    def test_a_boolean_is_not_a_note(self):
        """True is 1 in Python, and 1 is not a note anybody wrote down."""
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "bool.json")
        with open(path, "w") as handle:
            json.dump({"name": "b", "roles": {"kick": True}}, handle)
        with self.assertRaises(ValueError):
            drummap.load(path)

    def test_a_float_is_not_a_note(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "float.json")
        with open(path, "w") as handle:
            json.dump({"name": "f", "roles": {"kick": 36.9}}, handle)
        with self.assertRaises(ValueError):
            drummap.load(path)

    def test_a_note_written_as_text_is_not_a_note(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "text.json")
        with open(path, "w") as handle:
            json.dump({"name": "t", "roles": {"kick": "36"}}, handle)
        with self.assertRaises(ValueError):
            drummap.load(path)

    def test_roles_that_are_not_a_mapping_are_refused(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "list.json")
        with open(path, "w") as handle:
            json.dump({"name": "l", "roles": ["kick"]}, handle)
        with self.assertRaises(ValueError):
            drummap.load(path)

    def test_a_file_that_is_not_an_object_is_refused(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "top.json")
        with open(path, "w") as handle:
            json.dump(["kick"], handle)
        with self.assertRaises(ValueError):
            drummap.load(path)

    def test_a_name_cannot_walk_out_of_the_map_folder(self):
        """A name is a name: it may not reach a file the user did not choose."""
        root = tempfile.mkdtemp()
        folder = os.path.join(root, "drummaps")
        os.makedirs(folder)
        outside = os.path.join(root, "outside.json")
        with open(outside, "w") as handle:
            json.dump({"name": "outside", "roles": {"kick": 40}}, handle)
        with mock.patch.object(drummap, "search_paths", lambda: [folder]):
            for name in ("../outside", "../../../etc/passwd", "..",
                         os.path.join(root, "outside")):
                with self.assertRaises((ValueError, FileNotFoundError), msg=name):
                    drummap.load(name)
            # a path the user typed on purpose still works
            self.assertEqual(drummap.load(outside).note_for("kick"), 40)

    def test_a_broken_map_on_the_command_line_is_a_sentence_not_a_traceback(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "broken.json")
        with open(path, "w") as handle:
            json.dump({"name": "b", "roles": ["kick"]}, handle)
        code = cli.main(["--demo", "--llm", "off", "--drum-map", path,
                         "--out", os.path.join(folder, "band.mid")])
        self.assertEqual(code, 1)


class PadNameTest(unittest.TestCase):
    def test_pad_names_match_the_role_they_mean(self):
        for name, role in (("Kick 808", "kick"), ("BD", "kick"),
                           ("Snare Tight", "snare"), ("Closed Hat", "hat"),
                           ("Open Hat", "open_hat"), ("OH", "open_hat"),
                           ("Hat (Open)", "open_hat"),
                           ("Floor Tom", "floor_tom"), ("Ride 2", "ride"),
                           ("Crash Cymbal", "crash"), ("Tom 2", "mid_tom"),
                           ("Tom Low", "low_tom"), ("Tom Mid", "mid_tom"),
                           ("Hi-Hat", "hat")):
            self.assertEqual(drummap.match_pad(name), role, name)

    def test_a_pad_that_names_no_drum_matches_nothing(self):
        for name in ("Bongo", "Shaker", "", "Pad 3"):
            self.assertIsNone(drummap.match_pad(name), name)

    def test_a_rack_becomes_a_map_and_says_what_it_could_not_place(self):
        pads = ["Kick", "Snare", "Closed Hat", "Open Hat", "Bongo", "Ride"]
        built, unmatched = drummap.from_pad_names(pads)
        self.assertEqual(built.note_for("kick"), 36)
        self.assertEqual(built.note_for("snare"), 37)
        self.assertEqual(built.note_for("ride"), 41)
        self.assertEqual(len(unmatched), 1, unmatched)
        self.assertIn("Bongo", unmatched[0])

    def test_a_rack_with_nothing_recognisable_is_refused(self):
        with self.assertRaises(ValueError):
            drummap.from_pad_names(["Bongo", "Shaker"])

    def test_save_refuses_invalid_notes(self):
        folder = tempfile.mkdtemp()
        bad = drummap.DrumMap("bad", {"kick": 200}, "out of range")
        with self.assertRaises(ValueError):
            drummap.save(bad, os.path.join(folder, "bad.json"))

    def test_unknown_role_in_file_is_refused(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "typo.json")
        with open(path, "w") as handle:
            json.dump({"name": "typo", "roles": {"kikc": 36}}, handle)
        with self.assertRaises(ValueError):
            drummap.load(path)

    def test_pads_above_midi_127_are_reported_unmatched(self):
        pads = ["Kick"] + [""] * 91 + ["Snare"]  # Snare at offset 92 -> note 128
        built, unmatched = drummap.from_pad_names(pads)
        self.assertEqual(built.note_for("kick"), 36)
        self.assertEqual(built.note_for("snare"), drummap.GM_ROLES["snare"])
        self.assertTrue(any("out of range" in item for item in unmatched), unmatched)


class CommandLineTest(unittest.TestCase):
    def test_the_default_command_line_writes_gm(self):
        folder = tempfile.mkdtemp()
        out = os.path.join(folder, "band.mid")
        code = cli.main(["--demo", "--llm", "off", "--out", out])
        self.assertEqual(code, 0)
        from humppa import smf
        written = {n.pitch for track in smf.read(out).tracks
                   if track.name == "Drums" for n in track.notes}
        self.assertTrue(written <= set(drummap.GM_ROLES.values()), written)

    def test_a_map_on_the_command_line_moves_the_drums(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "kit.json")
        drummap.save(drummap.DrumMap("test kit",
                                     {**drummap.GM_ROLES, "kick": 41, "snare": 40},
                                     "kick and snare swapped"), path)
        out = os.path.join(folder, "band.mid")
        code = cli.main(["--demo", "--llm", "off", "--drum-map", path, "--out", out])
        self.assertEqual(code, 0)
        from humppa import smf
        written = {n.pitch for track in smf.read(out).tracks
                   if track.name == "Drums" for n in track.notes}
        self.assertIn(41, written)
        self.assertNotIn(36, written)

    def test_a_map_that_does_not_exist_is_refused_with_a_sentence(self):
        code = cli.main(["--demo", "--llm", "off", "--drum-map", "nope"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
