"""The command line refuses what it cannot do, in a sentence.

A number the arranger cannot use and a key it cannot read used to reach the
writer and come back as a traceback, or worse, be ignored while the output said
something else. A command line is a user interface: it answers in words.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(argv)
    return code, out.getvalue()


class TempoTest(unittest.TestCase):
    def setUp(self):
        self.out = os.path.join(tempfile.mkdtemp(), "band.mid")

    def test_a_tempo_that_is_not_a_number_is_refused(self):
        code, text = run(["--demo", "--tempo", "nan", "--out", self.out])
        self.assertEqual(code, 1)
        self.assertIn("tempo", text.lower())

    def test_a_negative_tempo_is_refused(self):
        code, text = run(["--demo", "--tempo", "-10", "--out", self.out])
        self.assertEqual(code, 1)
        self.assertIn("tempo", text.lower())

    def test_a_tempo_of_zero_is_refused(self):
        code, text = run(["--demo", "--tempo", "0", "--out", self.out])
        self.assertEqual(code, 1)
        self.assertIn("tempo", text.lower())

    def test_an_absurd_tempo_is_refused(self):
        code, _ = run(["--demo", "--tempo", "5000", "--out", self.out])
        self.assertEqual(code, 1)

    def test_a_normal_tempo_still_works(self):
        code, _ = run(["--demo", "--tempo", "96", "--out", self.out])
        self.assertEqual(code, 0)


class KeyTest(unittest.TestCase):
    def setUp(self):
        self.out = os.path.join(tempfile.mkdtemp(), "band.mid")

    def test_a_key_that_cannot_be_read_is_refused_not_ignored(self):
        code, text = run(["--demo", "--key", "Zzz", "--out", self.out])
        self.assertEqual(code, 1)
        self.assertIn("key", text.lower())

    def test_a_key_that_can_be_read_is_used(self):
        code, text = run(["--demo", "--key", "Dm", "--out", self.out])
        self.assertEqual(code, 0)
        self.assertIn("D minor", text)


if __name__ == "__main__":
    unittest.main()
