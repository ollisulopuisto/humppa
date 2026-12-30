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

    def test_none_replies_still_count_toward_max_calls(self):
        from humppa.cli import Chooser

        class FailingModel:
            available = True

            def __init__(self):
                self.calls = 0

            def pick(self, kind, context, options):
                self.calls += 1
                return None

        model = FailingModel()
        chooser = Chooser(model, max_calls=2)
        for _ in range(5):
            chooser.pick("chord", {}, ["Am", "F"])
        self.assertEqual(model.calls, 2)


if __name__ == "__main__":
    unittest.main()


class StubModel:
    """A model that answers nothing, and counts how often it was asked."""

    def __init__(self, answer=None):
        self.calls = 0
        self.answer = answer
        self.available = True

    def pick(self, kind, context, options):
        self.calls += 1
        return self.answer


class BudgetTest(unittest.TestCase):
    def test_the_budget_counts_calls_not_answers(self):
        """A model that answers nothing used to be asked without a limit."""
        from humppa.cli import Chooser
        model = StubModel(answer=None)
        chooser = Chooser(model, 3)
        for _ in range(10):
            chooser.pick("chord", {}, ["1", "2"])
        self.assertEqual(model.calls, 3, "the budget did not bound the calls")

    def test_a_budget_of_zero_asks_nothing(self):
        from humppa.cli import Chooser
        model = StubModel(answer=("1", "because"))
        chooser = Chooser(model, 0)
        self.assertIsNone(chooser.pick("chord", {}, ["1", "2"]))
        self.assertEqual(model.calls, 0)

    def test_a_model_that_answers_stops_at_the_budget_too(self):
        from humppa.cli import Chooser
        model = StubModel(answer=("1", "because"))
        chooser = Chooser(model, 2)
        for _ in range(5):
            chooser.pick("chord", {}, ["1", "2"])
        self.assertEqual(model.calls, 2)
