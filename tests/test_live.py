import contextlib
import io
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port, wait_for_notes

from humppa import fretboard as fb
from humppa.live_cli import main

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
        code = main([*argv, "--send-port", str(SEND), "--reply-port", str(REPLY)])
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
        # the clip lands first and its notes a moment later, which is what a
        # loaded machine does and what this test used to read as an empty clip
        self.live.note_delay = 0.2
        code, text = run(["--role", "bass", "--from-track", "1", "--to-track", "2"])
        self.assertEqual(code, 0, text)
        self.assertTrue(wait_for_notes(self.live, 1, 0, at_least=9),
                        "nothing was written")
        written = self.live.tracks[1]["clips"][0]["notes"]
        self.assertGreater(len(written), 8)
        self.assertIn("playability problems: 0", text)
        for pitch, _start, dur, _velocity in written:
            self.assertTrue(28 <= pitch <= 45, f"{pitch} is outside the bass")
            self.assertGreater(dur, 0)
        self.assertEqual(len(written), len({(p, s) for p, s, d, v in written}))
        self.assertTrue(wait_for(lambda: self.live.tracks[1]["name"].startswith("bass: ")),
                        f"target track was not renamed: {self.live.tracks[1]['name']!r}")

    def test_band_renames_each_target_track(self):
        for name in ("T3", "T4", "T5"):
            self.live.add_track(name)
        code, text = run(["--role", "band", "--from-track", "1", "--to-track", "2"])
        self.assertEqual(code, 0, text)
        expected = ("bass: ", "rhythm: ", "harmony: ", "drums: ")
        self.assertTrue(wait_for(
            lambda: all(self.live.tracks[i + 1]["name"].startswith(prefix)
                        for i, prefix in enumerate(expected))
        ), [t["name"] for t in self.live.tracks])

    def test_band_creates_missing_midi_tracks(self):
        # setUp only has 2 tracks (Voice, New); band mode needs 4 target tracks
        code, text = run(["--role", "band", "--from-track", "1", "--to-track", "2"])
        self.assertEqual(code, 0, text)
        expected = ("bass: ", "rhythm: ", "harmony: ", "drums: ")
        self.assertTrue(wait_for(
            lambda: len(self.live.tracks) >= 5
            and all(self.live.tracks[i + 1]["name"].startswith(prefix)
                    for i, prefix in enumerate(expected))
        ), [t["name"] for t in self.live.tracks])

    def test_next_slot_picks_first_empty_slot(self):
        self.live.tracks[1]["clips"][0] = {"notes": [], "length": 4.0, "name": "old"}
        code, text = run(["--role", "bass", "--from-track", "1", "--to-track", "2",
                          "--slot", "1", "--next-slot"])
        self.assertEqual(code, 0, text)
        self.assertIn("slot 2", text)
        self.assertTrue(wait_for_notes(self.live, 1, 1, at_least=9))
        for name in ("T3", "T4", "T5"):
            self.live.add_track(name)
        self.live.tracks[3]["clips"][1] = {"notes": [], "length": 4.0, "name": "old"}
        code, text = run(["--role", "band", "--from-track", "1", "--to-track", "2",
                          "--slot", "1", "--next-slot"])
        self.assertEqual(code, 0, text)
        self.assertTrue(wait_for(lambda: all(2 in self.live.tracks[i]["clips"]
                                             for i in range(1, 5))))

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

    def test_rejects_out_of_range_target_and_slot(self):
        code, text = run(["--role", "bass", "--from-track", "1", "--to-track", "99"])
        self.assertEqual(code, 1, text)
        code, text = run(["--role", "bass", "--from-track", "1", "--to-track", "2",
                          "--slot", "0"])
        self.assertEqual(code, 1, text)
        code, text = run(["--role", "bass", "--from-track", "1", "--to-track", "2",
                          "--slot", "-1"])
        self.assertEqual(code, 1, text)

    def test_muted_notes_are_ignored(self):
        from humppa.live_osc import Live
        self.live.tracks[0]["clips"][1] = {
            "notes": [(60, 0.0, 1.0, 96)], "length": 4.0, "name": "muted",
        }
        real_handle = self.live._handle

        def with_muted(message, args):
            if message == "/live/clip/get/notes" and args[:2] == [0, 1]:
                return [0, 1, 60, 0.0, 1.0, 96, 1, 64, 1.0, 1.0, 96, 0]
            return real_handle(message, args)

        self.live._handle = with_muted
        client = Live("127.0.0.1", SEND, REPLY)
        try:
            clips = client.describe()["tracks"][0].clips
            notes = client.read_notes(clips)[1]["notes"]
            self.assertEqual([n.pitch for n in notes], [64])
        finally:
            client.close()

    def test_add_notes_chunks_large_clips(self):
        from humppa.live_osc import Live
        client = Live("127.0.0.1", SEND, REPLY)
        try:
            many = [fb.Note(pitch=60, start=i * 0.25, dur=0.2, velocity=90)
                    for i in range(450)]
            client.create_clip(1, 0, 112.5)
            client.add_notes(1, 0, many)
            self.assertTrue(wait_for(
                lambda: len(self.live.tracks[1]["clips"].get(0, {}).get("notes", [])) == 450
            ), "not all chunked notes arrived")
            adds = [m for m, _ in self.live.writes if m == "/live/clip/add/notes"]
            self.assertGreater(len(adds), 1, "large clip was sent in one UDP packet")
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
