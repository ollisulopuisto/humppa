"""Which slots hold a clip, told the way AbletonOSC tells it."""
import contextlib
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port, wait_for_notes

from humppa import live_cli, osc
from humppa.live_osc import Live

LINE = [(60 + step % 5, float(step), 1.0, 96) for step in range(16)]


def clip(name="", **more):
    return {"name": name, "notes": list(LINE), "length": 16.0, **more}


class Slots(unittest.TestCase):
    def setUp(self):
        self.send, self.reply = free_udp_port(), free_udp_port()
        self.live = FakeLive(self.send)
        self.addCleanup(self.live.stop)

    def read(self):
        client = Live(send_port=self.send, reply_port=self.reply, timeout=0.5)
        try:
            return client.describe()["tracks"]
        finally:
            client.close()

    def write(self, *extra):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = live_cli.main(["--role", "bass", "--from-track", "1", "--to-track", "2",
                                  "--send-port", str(self.send), "--reply-port",
                                  str(self.reply), "--json", *extra])
        return code, json.loads(said.getvalue().strip().splitlines()[-1])

    def test_nil_survives_the_wire(self):
        self.assertEqual(osc.decode(osc.encode("/x", 0, None, "a", None, ""))[1],
                         [0, None, "a", None, ""])

    def test_a_clip_after_an_empty_slot_is_found(self):
        self.live.add_track("Voice", {2: clip("tune")})
        self.assertEqual([c["slot"] for c in self.read()[0].clips], [2])

    def test_a_clip_nobody_named_is_a_clip(self):
        self.live.add_track("Voice", {0: clip()})
        self.assertEqual(len(self.read()[0].clips), 1)

    def test_an_audio_clip_does_not_stop_the_set_being_read(self):
        self.live.add_track("Voice", {0: clip("tune")})
        self.live.add_track("Guitar take", {0: clip("take", audio=True)})
        tracks = self.read()
        self.assertEqual(len(tracks[0].clips), 1)
        self.assertEqual(tracks[1].clips, [])

    def test_a_second_write_takes_the_next_slot_and_leaves_the_first_alone(self):
        self.live.add_track("Voice", {0: clip("tune")})
        self.live.add_track("Bass", {})
        code, _ = self.write("--next-slot")
        self.assertEqual(code, 0)
        self.assertTrue(wait_for_notes(self.live, 1, 0))
        first = list(self.live.tracks[1]["clips"][0]["notes"])
        code, said = self.write("--next-slot")
        self.assertEqual(code, 0)
        self.assertEqual(said["written"]["slot"], 2)
        self.assertTrue(wait_for_notes(self.live, 1, 1))
        self.assertEqual(self.live.tracks[1]["clips"][0]["notes"], first)

    def test_an_unnamed_clip_is_not_written_over_without_asking(self):
        self.live.add_track("Voice", {0: clip("tune")})
        self.live.add_track("Bass", {0: clip()})
        code, said = self.write()
        self.assertEqual(code, 1)
        self.assertIn("already has a clip", said["error"])

    def test_one_clip_is_the_line_and_not_all_of_them_at_once(self):
        """Two takes on a track both start at beat zero; together they are no tune."""
        low = [(48, float(step), 1.0, 96) for step in range(8)]
        self.live.add_track("Voice", {1: clip("take 1"), 3: clip("take 2", notes=low)})
        self.live.add_track("Bass", {})
        for playing, extra, slot, notes in ((-1, (), 2, 16), (3, (), 4, 8),
                                            (3, ("--from-slot", "2"), 2, 16)):
            self.live.tracks[0]["playing"] = playing
            code, said = self.write("--dry-run", *extra)
            self.assertEqual(code, 0)
            self.assertEqual((said["source"]["slot"], said["source"]["notes"]), (slot, notes))

    def test_a_slot_with_no_line_in_it_is_refused(self):
        self.live.add_track("Voice", {0: clip("tune")})
        self.live.add_track("Bass", {})
        code, said = self.write("--from-slot", "3")
        self.assertEqual(code, 1)
        self.assertIn("slot 3", said["error"])

    def test_a_full_track_gets_a_new_scene_to_write_into(self):
        self.live.add_track("Voice", {0: clip("tune")})
        self.live.add_track("Bass", {slot: clip() for slot in range(8)})
        code, said = self.write("--next-slot")
        self.assertEqual(code, 0)
        self.assertEqual(said["written"]["slot"], 9)
        self.assertTrue(wait_for_notes(self.live, 1, 8))

    def test_a_slot_far_past_the_last_scene_is_refused(self):
        self.live.add_track("Voice", {0: clip("tune")})
        self.live.add_track("Bass", {})
        code, said = self.write("--slot", "60")
        self.assertEqual(code, 1)
        self.assertIn("scene", said["error"])
        self.assertEqual(self.live.scenes, 8)

    def test_a_refusal_reaches_the_panel_as_json(self):
        """The panel parses the answer: plain text there hides the reason."""
        self.live.add_track("Voice", {})
        code, said = self.write()
        self.assertEqual(code, 1)
        self.assertIn("no MIDI notes", said["error"])


if __name__ == "__main__":
    unittest.main()
