"""A second press is a second take: other styles, in the next slot, with a name on it."""
import contextlib
import io
import json
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port

from humppa import band, cli, live_cli, styles
from humppa import fretboard as fb


def demo():
    return [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in cli.demo_line().tracks[0].notes]


class Casts(unittest.TestCase):
    def arrange(self, take):
        return band.arrange_band(demo(), 96.0, 4.0, 16, humanise=0.0, take=take)

    def test_every_style_a_take_names_exists(self):
        for take in band.TAKES:
            for role, slug in take.styles.items():
                instrument = band.DEFAULT_INSTRUMENT[role]
                self.assertTrue(styles.has_style(instrument, slug), f"{take.name}: {slug}")

    def test_the_first_take_is_the_band_there_has_always_been(self):
        plain = band.arrange_band(demo(), 96.0, 4.0, 16, humanise=0.0)
        for role in band.BAND:
            self.assertEqual(self.arrange(0).notes(role), plain.notes(role))

    def test_no_two_takes_are_the_same_band(self):
        played = [tuple(tuple((n.pitch, n.start) for n in self.arrange(take).notes(role))
                        for role in self.arrange(take).parts) for take in range(len(band.TAKES))]
        self.assertEqual(len(set(played)), len(band.TAKES))

    def test_every_take_is_clean_and_playable_on_the_demo(self):
        for take in range(len(band.TAKES)):
            got = self.arrange(take)
            self.assertEqual(got.findings, [], got.take.name)
            self.assertEqual(fb.validate(fb.GUITAR, got.notes("rhythm"), 96.0), [])

    def test_after_the_last_take_they_come_round_again(self):
        self.assertEqual(self.arrange(len(band.TAKES)).take, band.TAKES[0])

    def test_radiohead_take_uses_radiohead_chord_pool(self):
        plain = [c.name() for c in self.arrange(0).plan.chords]
        rh_idx = next(i for i, t in enumerate(band.TAKES) if t.name == "radiohead")
        rh = [c.name() for c in self.arrange(rh_idx).plan.chords]
        self.assertNotEqual(rh, plain, "radiohead take did not widen the chord pool")

    def test_band_takes_use_the_bowed_string_section(self):
        ws_idx = next(i for i, t in enumerate(band.TAKES) if t.name == "with strings")
        got = self.arrange(ws_idx)
        strings_notes = got.notes("strings")
        self.assertTrue(strings_notes)
        self.assertTrue(all(n.role == "section" and n.string >= 0 for n in strings_notes))

    def test_default_humanise_has_no_same_string_overlaps_on_bass_or_guitar(self):
        for take in range(len(band.TAKES)):
            got = band.arrange_band(demo(), 96.0, 4.0, 16, take=take)
            for role, board in (("bass", fb.BASS), ("rhythm", fb.GUITAR)):
                overlaps = [p for p in fb.validate(board, got.notes(role), 96.0)
                            if "two notes on the" in p]
                self.assertEqual(overlaps, [],
                                 f"{got.take.name} {role}: {overlaps[:3]}")


class Presses(unittest.TestCase):
    def setUp(self):
        self.send, self.reply = free_udp_port(), free_udp_port()
        self.live = FakeLive(self.send)
        self.addCleanup(self.live.stop)
        self.live.add_track("Voice", {0: {"name": "tune", "length": 64.0, "notes": [
            (n.pitch, n.start, n.dur, n.velocity) for n in demo()]}})
        for name in ("a", "b", "c", "d"):
            self.live.add_track(name)

    def press(self, *extra):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = live_cli.main(["--from-track", "1", "--to-track", "2", "--next-slot",
                                  "--send-port", str(self.send), "--reply-port",
                                  str(self.reply), "--json", *extra])
        self.assertEqual(code, 0, said.getvalue())
        time.sleep(0.1)
        return json.loads(said.getvalue().strip().splitlines()[-1])

    def names(self, track):
        return [clip["name"] for _, clip in sorted(self.live.tracks[track]["clips"].items())]

    def test_each_press_of_the_band_is_the_next_take_and_says_so_on_the_clip(self):
        self.assertEqual([self.press("--role", "band")["take"] for _ in range(3)],
                         [take.name for take in band.TAKES[:3]])
        for track in range(1, 5):
            self.assertEqual(self.names(track), [take.name for take in band.TAKES[:3]])

    def test_moving_the_first_slot_down_starts_the_takes_again(self):
        self.press("--role", "band")
        self.assertEqual(self.press("--role", "band", "--slot", "2")["take"],
                         band.TAKES[0].name)

    def test_a_clip_of_your_own_is_not_a_take(self):
        self.live.tracks[2]["clips"][0] = {"name": "my riff", "length": 4.0, "notes": []}
        said = self.press("--role", "band")
        self.assertEqual((said["take"], said["written"][0]["slot"]), (band.TAKES[0].name, 2))

    def test_a_take_can_be_asked_for_by_number(self):
        self.assertEqual(self.press("--role", "band", "--take", "3")["take"],
                         band.TAKES[2].name)

    def test_a_single_part_goes_through_its_own_styles(self):
        used = [self.press("--role", "bass")["style"] for _ in range(4)]
        self.assertEqual(used, ["driving", "sparse", "walking", "driving"])
        self.assertEqual(self.names(1), used)

    def test_a_style_that_was_asked_for_is_the_one_played(self):
        used = [self.press("--role", "bass", "--style", "walking")["style"] for _ in range(2)]
        self.assertEqual(used, ["walking", "walking"])


if __name__ == "__main__":
    unittest.main()
