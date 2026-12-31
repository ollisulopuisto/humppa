"""Where a write lands when nobody said where.

The README says `--to-track` defaults to the track after the source. It used to
be clamped to the last track the set already had, so in a one-track set the
default came back as the source track itself and the next track was never
created: a default write landed on top of the line it was arranging around.
"""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port, wait_for_notes

from humppa.live_cli import main

SEND, REPLY = free_udp_port(), free_udp_port()

MELODY = [(57, 0.0, 1.0, 96), (60, 1.0, 0.5, 96), (59, 1.5, 0.5, 96),
          (57, 2.0, 1.0, 96), (52, 3.0, 1.0, 96),
          (53, 4.0, 1.0, 96), (57, 5.0, 1.0, 96), (60, 6.0, 2.0, 96),
          (62, 8.0, 1.0, 96), (60, 9.0, 1.0, 96), (57, 10.0, 0.5, 96),
          (55, 10.5, 0.5, 96), (57, 11.0, 1.0, 96),
          (52, 12.0, 4.0, 96)]


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main([*argv, "--send-port", str(SEND), "--reply-port", str(REPLY)])
    return code, out.getvalue()


class DefaultTarget(unittest.TestCase):
    def setUp(self):
        self.live = FakeLive(SEND)
        self.live.add_track("Voice", {0: {"notes": MELODY, "length": 16.0,
                                          "name": "line"}})

    def tearDown(self):
        self.live.stop()

    def test_a_one_track_set_gets_a_track_to_write_into(self):
        code, text = run(["--role", "bass", "--from-track", "1"])
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.live.tracks), 2,
                         "the write had nowhere to go and did not make a track")
        self.assertTrue(wait_for_notes(self.live, 1, 0, at_least=8),
                        "nothing was written into the new track")

    def test_the_line_it_arranged_around_is_left_alone(self):
        code, text = run(["--role", "bass", "--from-track", "1"])
        self.assertEqual(code, 0, text)
        self.assertEqual(self.live.tracks[0]["clips"][0]["notes"], MELODY,
                         "the default write landed on the source track")

    def test_a_dry_run_says_which_track_it_would_make(self):
        """A dry run creates nothing, so it counts the track a real run would."""
        code, text = run(["--role", "bass", "--from-track", "1", "--dry-run"])
        self.assertEqual(code, 0, text)
        self.assertIn("would create track 2", text)
        self.assertEqual(len(self.live.tracks), 1, "the dry run created a track")

    def test_a_band_dry_run_says_which_tracks_it_would_make(self):
        code, text = run(["--role", "band", "--from-track", "1", "--dry-run"])
        self.assertEqual(code, 0, text)
        self.assertIn("would create track 2", text)
        self.assertIn("would create track 5", text)
        self.assertEqual(len(self.live.tracks), 1, "the dry run created a track")

    def test_a_two_track_set_still_uses_the_next_one(self):
        self.live.add_track("New")
        code, text = run(["--role", "bass", "--from-track", "1"])
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.live.tracks), 2, "it made a track it did not need")
        self.assertTrue(wait_for_notes(self.live, 1, 0, at_least=8),
                        "nothing was written into the next track")


if __name__ == "__main__":
    unittest.main()
