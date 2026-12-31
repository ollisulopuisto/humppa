"""Loose where the band breathes, tight where it pushes.

His words: "some points we want loose, some points we want the bad closer
together". A loud section is played tight, a quiet one is allowed to drift and
swing, and nothing moves unless the arrangement asks for it.
"""
import contextlib
import importlib.util
import inspect
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port, wait_for_notes

from humppa import arrange, feel
from humppa.live_cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_spec = importlib.util.spec_from_file_location(
    "make_device", os.path.join(ROOT, "device", "make_device.py"))
make_device = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_device)


def a_plan():
    """Eight bars with a quiet first half and a loud second one."""
    line = [arrange.fb.Note(pitch=pitch, start=float(bar * 4), dur=3.0, velocity=96)
            for bar, pitch in enumerate([57, 60, 59, 57, 62, 64, 62, 57])]
    return arrange.make_plan(line, 96.0, 4.0, 8, tonic=9, mode="minor")


def a_part(plan):
    return [arrange.fb.Note(pitch=45 + (index % 3), start=float(bar * 4 + beat),
                            dur=0.4, velocity=96)
            for bar in range(plan.bars)
            for index, beat in enumerate((0.0, 1.0, 2.0, 3.0))]


def drift(original, played, bars):
    """How far the notes in these bars moved off the grid, at most."""
    moved = [abs(a.start - b.start) for a, b in zip(original, played, strict=True)
             if int(a.start // 4) in bars]
    return max(moved) if moved else 0.0


class BySection(unittest.TestCase):
    def setUp(self):
        self.plan = a_plan()
        self.notes = a_part(self.plan)
        self.flat = feel.humanise(self.notes, amount=0.3, swing=0.0, seed=7,
                                  bar_len=self.plan.bar_len)
        self.sectioned = feel.by_section(self.notes, self.plan, amount=0.3,
                                         swing=0.0, seed=7)

    def bars_where(self, loud):
        return [bar for bar in range(self.plan.bars)
                if (self.plan.section_of(bar).energy >= feel.TIGHT) == loud]

    def test_the_fixture_has_both_kinds_of_section(self):
        self.assertTrue(self.bars_where(loud=True), "no loud section to test")
        self.assertTrue(self.bars_where(loud=False), "no quiet section to test")

    def test_a_loud_section_is_tighter_than_it_would_have_been(self):
        loud = self.bars_where(loud=True)
        self.assertLess(drift(self.notes, self.sectioned, loud),
                        drift(self.notes, self.flat, loud))

    def test_a_quiet_section_is_looser_than_it_would_have_been(self):
        quiet = self.bars_where(loud=False)
        self.assertGreater(drift(self.notes, self.sectioned, quiet),
                           drift(self.notes, self.flat, quiet))

    def test_it_plays_the_same_way_twice(self):
        again = feel.by_section(self.notes, self.plan, amount=0.3, swing=0.0, seed=7)
        self.assertEqual([(n.pitch, n.start) for n in again],
                         [(n.pitch, n.start) for n in self.sectioned])

    def test_every_note_is_still_there(self):
        self.assertEqual(sorted(n.pitch for n in self.sectioned),
                         sorted(n.pitch for n in self.notes))

    def test_the_flag_is_off_by_default(self):
        """The flat path is the one the demo is written against."""
        default = inspect.signature(
            arrange.arrange_for_role).parameters["feel_sections"].default
        self.assertFalse(default)

    def test_asking_for_it_changes_how_the_part_is_played(self):
        instrument = arrange.instruments.INSTRUMENTS["electric-bass"]
        _plan, flat, *_ = arrange.arrange_for_role(self.notes, 96.0, 4.0, 8,
                                                   "bass", instrument)
        _plan2, sectioned, *_ = arrange.arrange_for_role(self.notes, 96.0, 4.0, 8,
                                                         "bass", instrument,
                                                         feel_sections=True)
        self.assertNotEqual([round(note.start, 6) for note in flat.notes],
                            [round(note.start, 6) for note in sectioned.notes])


MELODY = [(57, 0.0, 1.0, 96), (60, 1.0, 0.5, 96), (59, 1.5, 0.5, 96),
          (57, 2.0, 1.0, 96), (52, 3.0, 1.0, 96),
          (53, 4.0, 1.0, 96), (57, 5.0, 1.0, 96), (60, 6.0, 2.0, 96),
          (62, 8.0, 1.0, 96), (60, 9.0, 1.0, 96), (57, 10.0, 0.5, 96),
          (55, 10.5, 0.5, 96), (57, 11.0, 1.0, 96),
          (52, 12.0, 4.0, 96)]


class TheCommandLine(unittest.TestCase):
    """The flag has to reach the single role, not only the band's path."""

    def setUp(self):
        self.send, self.reply = free_udp_port(), free_udp_port()
        self.live = FakeLive(self.send)
        self.live.add_track("Voice", {0: {"notes": MELODY, "length": 16.0,
                                          "name": "line"}})
        self.live.add_track("Flat")
        self.live.add_track("Sections")

    def tearDown(self):
        self.live.stop()

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([*args, "--send-port", str(self.send),
                         "--reply-port", str(self.reply)])
        return code, out.getvalue()

    def starts(self, track):
        return [round(start, 4) for _pitch, start, _dur, _velocity
                in self.live.tracks[track]["clips"][0]["notes"]]

    def test_the_single_role_takes_the_feel(self):
        flat, flat_text = self.run_cli("--role", "bass", "--from-track", "1",
                                       "--to-track", "2", "--feel", "flat")
        self.assertEqual(flat, 0, flat_text)
        sectioned, sectioned_text = self.run_cli("--role", "bass", "--from-track",
                                                 "1", "--to-track", "3",
                                                 "--feel", "sections")
        self.assertEqual(sectioned, 0, sectioned_text)
        self.assertTrue(wait_for_notes(self.live, 1, 0, at_least=8), "nothing written")
        self.assertTrue(wait_for_notes(self.live, 2, 0, at_least=8), "nothing written")
        self.assertNotEqual(self.starts(1), self.starts(2),
                            "the feel flag never reached the single-role path")


class TheDeviceMenu(unittest.TestCase):
    def test_the_device_offers_the_feel_and_in_the_same_order(self):
        """The menu sends the index, so band.js and the panel are one list."""
        with open(os.path.join(ROOT, "device", "band.js")) as handle:
            source = handle.read()
        listed = source.split("const FEELS = [", 1)[1].split("];", 1)[0]
        js = [item.strip().strip("'\"") for item in listed.replace("\n", " ").split(",")]
        js = [item for item in js if item]
        menu = None
        for box in make_device.patcher()["patcher"]["boxes"]:
            if box["box"]["id"] == "obj-feel":
                menu = [item for item in box["box"]["items"] if item != ","]
        self.assertIsNotNone(menu, "the panel has no feel menu")
        self.assertEqual(js, menu, "the feel menu and band.js disagree")
        self.assertIn("sections", menu)


if __name__ == "__main__":
    unittest.main()
