"""What the docs say about the tests is what the tests are.

A count in a README is a claim, and a claim that is wrong makes every other
claim in the file cheaper. This holds the number in the docs to the number of
tests that exist, so the two cannot drift apart without a red test.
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


class DocsTest(unittest.TestCase):
    def test_the_readme_states_the_number_of_tests_that_exist(self):
        stated = documented("README.md", r"(\d+|ninety-three|sixty-three|fifty-two) tests?")
        self.assertTrue(stated, "the README does not say how many tests there are")
        for number in stated:
            self.assertEqual(number, count_tests(),
                             "the README says a number of tests that is not the "
                             "number of tests")

    def test_the_agents_file_states_the_number_of_tests_that_exist(self):
        stated = documented("AGENTS.md", r"#\s*(\d+|ninety-three|sixty-three|fifty-two) tests")
        self.assertTrue(stated, "AGENTS.md does not say how many tests there are")
        for number in stated:
            self.assertEqual(number, count_tests(),
                             "AGENTS.md says a number of tests that is not the "
                             "number of tests")
