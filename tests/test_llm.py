import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa.llm import Model

REPLY = {"choices": [{"message": {"content": json.dumps({"pick": "c2", "why": "the 9th"})}}]}


class Handler(BaseHTTPRequestHandler):
    reply = REPLY

    def do_GET(self):
        body = json.dumps({"data": [{"id": "test-model"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        body = json.dumps(self.reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Llm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.endpoint = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_picks_an_option_from_the_menu(self):
        model = Model(endpoint=self.endpoint)
        answer = model.pick("flourish", {"section": "A", "bar": 1, "beat": 1.5,
                                         "chord": "Am7", "next": "Dm7",
                                         "position": 5, "holding": ["A1 finger 1"],
                                         "free": [2, 3, 4],
                                         "options": ["c1: E2", "c2: G2"]},
                            ["c1", "c2", "rest"])
        self.assertEqual(answer, ("c2", "the 9th"))

    def test_an_answer_off_the_menu_is_refused(self):
        Handler.reply = {"choices": [{"message": {"content": '{"pick": "c9"}'}}]}
        model = Model(endpoint=self.endpoint)
        self.assertIsNone(model.pick("flourish", {"section": "A", "bar": 1, "beat": 1,
                                                  "chord": "Am", "next": "Am",
                                                  "position": 5, "holding": [],
                                                  "free": [1, 2, 3, 4],
                                                  "options": ["c1"]}, ["c1", "rest"]))
        Handler.reply = REPLY

    def test_a_dead_endpoint_falls_back_quietly(self):
        model = Model(endpoint="http://127.0.0.1:9", timeout=0.4)
        self.assertIsNone(model.pick("flourish", {"section": "A", "bar": 1, "beat": 1,
                                                  "chord": "Am", "next": "Am",
                                                  "position": 5, "holding": [],
                                                  "free": [1, 2, 3, 4],
                                                  "options": ["c1"]}, ["c1"]))
        self.assertFalse(model.available)


if __name__ == "__main__":
    unittest.main()
