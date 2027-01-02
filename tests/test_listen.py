"""Blind A/B listening page: shuffled versions, playable page, recorded choice."""
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))

import listen
from lines import LINES

ROOT = Path(__file__).resolve().parent.parent


class ShuffleTest(unittest.TestCase):
    def fake_data(self, tag):
        return {line.name: {"tag": tag} for line in LINES}

    def test_every_line_once_and_versions_hidden_behind_a_and_b(self):
        sessions, mapping = listen.shuffled_sessions(
            LINES, self.fake_data("old"), self.fake_data("new"), seed=7)
        self.assertEqual({s["id"] for s in sessions},
                         {line.name for line in LINES})
        self.assertEqual(len(sessions), 20)
        by_id = {s["id"]: s for s in sessions}
        for row in mapping:
            session = by_id[row["line"]]
            self.assertEqual(session["a"]["tag"], row["a"])
            self.assertEqual(session["b"]["tag"], row["b"])
            self.assertNotEqual(row["a"], row["b"])

    def test_same_seed_is_reproducible_and_seed_changes_order(self):
        old, new = self.fake_data("old"), self.fake_data("new")
        first = listen.shuffled_sessions(LINES, old, new, seed=7)
        again = listen.shuffled_sessions(LINES, old, new, seed=7)
        other = listen.shuffled_sessions(LINES, old, new, seed=8)
        self.assertEqual([s["id"] for s in first[0]], [s["id"] for s in again[0]])
        self.assertNotEqual([s["id"] for s in first[0]], [s["id"] for s in other[0]])


class PageTest(unittest.TestCase):
    def test_page_has_play_controls_and_escaped_data(self):
        sessions = [{
            "id": "x", "name": "x", "description": "</script><b>",
            "tags": [], "bpm": 96.0, "signature": [4, 4], "bar_len": 4.0,
            "bars": 1, "a": {"line": [], "parts": {}},
            "b": {"line": [], "parts": {}},
        }]
        page = listen.build_page(sessions)
        self.assertIn("Play A", page)
        self.assertIn("Play B", page)
        self.assertIn("download choices", page)
        self.assertNotIn("</script><b>", page)
        self.assertIn("<\\/script><b>", page)

    def test_main_renders_two_versions_to_a_playable_session(self):
        with tempfile.TemporaryDirectory() as folder:
            code = listen.main([
                "--old", str(ROOT), "--new", str(ROOT), "--out", folder,
                "--line", "slow-ballad", "--line", "fast-reel",
            ])
            self.assertEqual(code, 0)
            manifest = json.loads((Path(folder) / "manifest.json").read_text())
            page = (Path(folder) / "index.html").read_text()
        self.assertEqual(len(manifest["order"]), 2)
        self.assertIn("slow-ballad", page)
        self.assertIn("Play A", page)
        self.assertIn('"parts"', page)


class ServerTest(unittest.TestCase):
    def test_served_page_records_a_choice_as_old_or_new(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            sessions, mapping = listen.shuffled_sessions(
                LINES[:2],
                {line.name: {"line": [], "parts": {}} for line in LINES[:2]},
                {line.name: {"line": [], "parts": {}} for line in LINES[:2]},
                seed=3)
            listen.write_session(out, "old", "new", sessions, mapping, 3)
            server = listen.BenchServer(("127.0.0.1", 0), out)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                conn = http.client.HTTPConnection(
                    "127.0.0.1", server.server_address[1], timeout=5)
                conn.request("GET", "/")
                response = conn.getresponse()
                page = response.read()
                self.assertEqual(response.status, 200)
                self.assertIn(b"Play A", page)
                row = mapping[0]
                payload = json.dumps({
                    "line": row["line"], "choice": "a", "listener": "tester"})
                conn.request("POST", "/choice", body=payload,
                             headers={"Content-Type": "application/json"})
                response = conn.getresponse()
                result = json.loads(response.read())
                self.assertEqual(response.status, 200)
                conn.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)
            self.assertTrue(result["ok"])
            self.assertEqual(result["record"]["version"], row["a"])
            choices = json.loads((out / "choices.json").read_text())
            self.assertEqual(len(choices), 1)
            self.assertEqual(choices[0]["listener"], "tester")
            self.assertEqual(choices[0]["line"], row["line"])


if __name__ == "__main__":
    unittest.main()
