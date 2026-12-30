"""What the docs say about the tests has to stay true without being edited.

A count in a README is a claim, and a claim that is wrong makes every other
claim in the file cheaper. It is also a claim that goes stale on every single
pull request: three files with the same number in them meant every branch
touched the same lines and every merge conflicted on them.

So the docs say how to run the suite and not how many tests are in it, and this
holds them to that: the command is there, and no number has crept back in.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = {"fifty-two": 52, "sixty-three": 63, "ninety-three": 93}


def count_tests():
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"))
    return suite.countTestCases()


def documented(path, pattern):
    with open(os.path.join(ROOT, path)) as handle:
        text = handle.read()
    found = []
    for match in re.finditer(pattern, text, re.IGNORECASE):
        raw = match.group(1).lower()
        found.append(WORDS[raw] if raw in WORDS else int(raw))
    return found


COMMAND = "python3 -m unittest discover -s tests"


class DocsTest(unittest.TestCase):
    def test_the_readme_says_how_to_run_the_suite(self):
        with open(os.path.join(ROOT, "README.md")) as handle:
            self.assertIn(COMMAND, handle.read())

    def test_the_agents_file_says_how_to_run_the_suite(self):
        with open(os.path.join(ROOT, "AGENTS.md")) as handle:
            self.assertIn(COMMAND, handle.read())

    def test_the_docs_do_not_state_a_number_of_tests(self):
        # a number here is a claim that goes stale on every pull request, and
        # three copies of it made every merge conflict on the same lines
        for path in ("README.md", "AGENTS.md"):
            with open(os.path.join(ROOT, path)) as handle:
                text = handle.read()
            stated = re.findall(r"(\d+|ninety-three|sixty-three|fifty-two) tests",
                                text, re.IGNORECASE)
            self.assertEqual(stated, [], f"{path} states a number of tests")

    def test_the_count_of_tests_is_still_known(self):
        # the number is not in the docs, but it is still a number: the suite
        # knows how many tests it has, and a test file that stopped being
        # discovered would show up here
        self.assertGreater(count_tests(), 100)
