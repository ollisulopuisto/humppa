"""The documented command reproduces the demo that ships.

The README tells a reader to run one command and look at what comes out. If the
committed plan sheet and MIDI cannot be reproduced by that command on a machine
that has nothing else installed, then the demo is not a reference: it is a
screenshot of somebody else's machine.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, "demo")


class DemoTest(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()

    def run_demo(self, *extra):
        path = os.path.join(self.out, "band.mid")
        code = cli.main(["--demo", "--out", path,
                         "--plan-md", os.path.join(self.out, "plan.md"),
                         "--tab", os.path.join(self.out, "bass.tab"), *extra])
        self.assertEqual(code, 0)
        return path

    def read(self, name):
        with open(os.path.join(self.out, name)) as handle:
            return handle.read()

    def test_the_plan_sheet_reproduces(self):
        """A machine with no model gets the sheet that is in the repository."""
        self.run_demo()
        with open(os.path.join(DEMO, "plan.md")) as handle:
            shipped = handle.read()
        self.assertEqual(self.read("plan.md"), shipped)

    def test_the_tab_reproduces(self):
        self.run_demo()
        with open(os.path.join(DEMO, "bass.tab")) as handle:
            shipped = handle.read()
        self.assertEqual(self.read("bass.tab"), shipped)

    def test_the_midi_reproduces(self):
        path = self.run_demo()
        with open(os.path.join(DEMO, "band.mid"), "rb") as handle:
            shipped = handle.read()
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), shipped)

    def test_no_model_is_probed_unless_asked(self):
        """Probing for a model nobody asked for used to land in the plan sheet."""
        self.run_demo()
        sheet = self.read("plan.md")
        self.assertNotIn("model problems", sheet)
        self.assertNotIn("model unreachable", sheet)
        self.assertIn("arranger: off", sheet)


if __name__ == "__main__":
    unittest.main()
