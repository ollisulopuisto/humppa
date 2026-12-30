import contextlib
import io
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import fretboard as fb
from humppa.live_cli import main
from fake_live import FakeLive, free_udp_port

# Chosen per run rather than fixed, so a stray listener on the machine cannot
# make the suite flaky. The device test keeps the real AbletonOSC ports, because
# those are what the device actually speaks to.
SEND, REPLY = free_udp_port(), free_udp_port()

MELODY = [(57, 0.0, 1.0, 96), (60, 1.0, 0.5, 96), (59, 1.5, 0.5, 96),
          (57, 2.0, 1.0, 96), (52, 3.0, 1.0, 96),
          (53, 4.0, 1.0, 96), (57, 5.0, 1.0, 96), (60, 6.0, 2.0, 96),
          (62, 8.0, 1.0, 96), (60, 9.0, 1.0, 96), (57, 10.0, 0.5, 96),
          (55, 10.5, 0.5, 96), (57, 11.0, 1.0, 96),
          (52, 12.0, 4.0, 96)]


def wait_for(predicate, seconds=3.0):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv + ["--send-port", str(SEND), "--reply-port", str(REPLY)])
    return code, out.getvalue()


class LiveRoundTrip(unittest.TestCase):
    def setUp(self):
        self.live = FakeLive(SEND)
        self.live.add_track("Voice", {0: {"notes": MELODY, "length": 16.0, "name": "line"}})
        self.live.add_track("New")

    def tearDown(self):
        self.live.stop()

    def test_list_shows_the_clip(self):
        code, text = run(["--list"])
        self.assertEqual(code, 0)
        self.assertIn("Voice", text)
        self.assertIn("14 notes", text)

    def test_writes_a_playable_bass_into_the_new_track(self):
        code, text = run(["--role", "bass", "--from-track", "1", "--to-track", "2"])
        self.assertEqual(code, 0, text)
        self.assertTrue(wait_for(lambda: 0 in self.live.tracks[1]["clips"]),
                        "nothing was written")
        written = self.live.tracks[1]["clips"][0]["notes"]
        self.assertGreater(len(written), 8)
        self.assertIn("playability problems: 0", text)
        for pitch, start, dur, velocity in written:
            self.assertTrue(28 <= pitch <= 45, f"{pitch} is outside the bass")
            self.assertGreater(dur, 0)
        self.assertEqual(len(written), len({(p, s) for p, s, d, v in written}))

    def test_refuses_an_occupied_slot(self):
        code, text = run(["--role", "harmony", "--from-track", "1", "--to-track", "1"])
        self.assertEqual(code, 1)
        self.assertIn("already has a clip", text)
        self.assertEqual(len(self.live.tracks[0]["clips"][0]["notes"]), len(MELODY))

    def test_overwrite_replaces_the_clip(self):
        code, text = run(["--role", "harmony", "--from-track", "1", "--to-track", "1",
                          "--overwrite"])
        self.assertEqual(code, 0, text)

        def replaced():
            # overwriting deletes the clip before writing the new one, so the
            # slot is empty for a moment; a loaded machine catches that moment
            clip = self.live.tracks[0]["clips"].get(0)
            if clip is None:
                return False
            notes = clip["notes"]
            return bool(notes) and notes != [tuple(n) for n in MELODY]

        self.assertTrue(wait_for(replaced), "the clip was not replaced")
        notes = self.live.tracks[0]["clips"][0]["notes"]
        self.assertNotEqual([tuple(n) for n in notes], [tuple(n) for n in MELODY])

    def test_dry_run_writes_nothing(self):
        code, _ = run(["--role", "rhythm", "--from-track", "1", "--to-track", "2",
                       "--dry-run"])
        self.assertEqual(code, 0)
        time.sleep(0.2)
        self.assertEqual(self.live.tracks[1]["clips"], {})


if __name__ == "__main__":
    unittest.main()
