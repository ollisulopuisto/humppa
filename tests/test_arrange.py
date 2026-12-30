import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli


class Arrangement(unittest.TestCase):
    def test_the_demo_band_is_playable_and_nobody_fights(self):
        out = tempfile.mkdtemp()
        plan = os.path.join(out, "plan.md")
        code = cli.main(["--demo", "--llm", "off", "--out", os.path.join(out, "b.mid"),
                         "--plan-md", plan, "--png", os.path.join(out, "b.png"),
                         "--tab", os.path.join(out, "b.tab")])
        self.assertEqual(code, 0)
        with open(plan) as handle:
            sheet = handle.read()
        self.assertIn("bass: every note playable", sheet)
        self.assertIn("guitar: every note playable", sheet)
        self.assertIn("keys: every note playable", sheet)
        self.assertIn("no clashes found", sheet)
        self.assertTrue(os.path.getsize(os.path.join(out, "b.mid")) > 200)


if __name__ == "__main__":
    unittest.main()
