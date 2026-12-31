"""Live answers once per 100 ms tick, so questions that can go together do."""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port

from humppa import live_cli, osc
from humppa.live_osc import Live


class RoundTrips(unittest.TestCase):
    def setUp(self):
        self.send, self.reply = free_udp_port(), free_udp_port()
        self.live = FakeLive(self.send)
        self.addCleanup(self.live.stop)
        notes = [(60 + step % 5, float(step), 1.0, 96) for step in range(16)]
        for track in range(12):
            self.live.add_track(f"Track {track}", {
                slot: {"name": f"{track}/{slot}", "length": 16.0,
                       "notes": [(p + track, s, d, v) for p, s, d, v in notes]}
                for slot in range(track % 4)})
        self.live.tick = 0.03

    def test_reading_a_big_set_takes_a_handful_of_ticks(self):
        client = Live(send_port=self.send, reply_port=self.reply)
        self.addCleanup(client.close)
        tracks = client.describe()["tracks"]
        self.assertLessEqual(self.live.ticks, 8)
        for index, track in enumerate(tracks):
            self.assertEqual(track.name, f"Track {index}")
            self.assertEqual([c["name"] for c in track.clips],
                             [f"{index}/{slot}" for slot in range(index % 4)])
            for clip in track.clips:
                self.assertEqual(clip["notes"][0].pitch, 60 + index)

    def test_a_band_press_takes_a_handful_of_ticks(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = live_cli.main(["--role", "band", "--from-track", "2", "--to-track", "3",
                                  "--next-slot", "--send-port", str(self.send),
                                  "--reply-port", str(self.reply), "--json"])
        self.assertEqual(code, 0)
        self.assertLessEqual(self.live.ticks, 12)

    def test_a_question_nobody_answers_is_the_one_named(self):
        self.live.tick = 0.0
        client = osc.Client("127.0.0.1", self.send, self.reply, timeout=0.3)
        self.addCleanup(client.close)
        with self.assertRaisesRegex(osc.OscError, "/live/nothing"):
            client.ask([("/live/song/get/tempo",), ("/live/nothing",)])


if __name__ == "__main__":
    unittest.main()
