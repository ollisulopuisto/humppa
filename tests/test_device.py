import importlib.util
import json
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive
from test_live import MELODY, wait_for, wait_for_notes

SEND, REPLY = 11000, 11001   # the device speaks to AbletonOSC on its real ports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Device(unittest.TestCase):
    def setUp(self):
        try:
            self.live = FakeLive(SEND)
        except OSError as exc:
            raise unittest.SkipTest(
                "UDP 11000 is already taken, probably by a running AbletonOSC; "
                "close Live to run the device test") from exc
        self.live.add_track("Voice", {0: {"notes": MELODY, "length": 16.0, "name": "line"}})
        for name in ("Bass", "Guitar", "Keys", "Drums"):
            self.live.add_track(name)

    def tearDown(self):
        self.live.stop()

    def test_the_style_menu_and_the_script_agree(self):
        """A live.menu sends an index: one extra item at the top shifts every style."""
        import re
        spec = importlib.util.spec_from_file_location(
            "make_device", os.path.join(ROOT, "device", "make_device.py"))
        make_device = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_device)
        menu = next(box["box"] for box in make_device.patcher()["patcher"]["boxes"]
                    if box["box"]["id"] == "obj-style")
        items = [item for item in menu["items"] if item != ","]
        script = os.path.join(ROOT, "device", "band.js")
        with open(script) as handle:
            js = handle.read()
        styles = re.search(r"const STYLES = \[(.*?)\];", js, re.S).group(1)
        listed = re.findall(r"'([a-z]+)'", styles)
        self.assertEqual(listed, items,
                         "the menu and the script disagree about the styles")
        self.assertEqual(listed[0], "auto", "the menu starts with auto")
        from humppa import styles as stylesmod
        known = {st.slug for slist in stylesmod.STYLES.values() for st in slist}
        self.assertTrue(known <= set(items),
                        f"device style menu missing: {sorted(known - set(items))}")

    def test_opening_the_device_probes_and_reads_the_set(self):
        """On open the panel refreshes; it must not decide there is no python first."""
        env = dict(os.environ, NODE_PATH=os.path.join(ROOT, "device", "test"))
        result = subprocess.run(   # noqa: PLW1510  the return code is checked below
            ["node", os.path.join(ROOT, "device", "test", "load.js"), ROOT],
            capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        outlet = json.loads(result.stdout.strip().split("\n")[-1])
        said = " ".join(str(part) for item in outlet for part in item)
        self.assertNotIn("no python3 found", said,
                         "the device decided there was no python before probing")
        self.assertIn("Live:", said, "opening the device did not read the set")

    def run_device(self, role_index="1"):
        env = dict(os.environ, NODE_PATH=os.path.join(ROOT, "device", "test"))
        result = subprocess.run(   # noqa: PLW1510  the return code is checked below
            ["node", os.path.join(ROOT, "device", "test", "run.js"), ROOT, role_index],
            capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        outlet = json.loads(result.stdout.strip().split("\n")[-1])
        statuses = [item[1] for item in outlet
                    if len(item) > 1 and item[0] == "status" and isinstance(item[1], str)]
        return outlet, statuses

    def test_one_press_arranges_the_whole_band(self):
        _outlet, statuses = self.run_device("0")     # band, the first menu item
        line = next((s for s in statuses if s.startswith("band:")), None)
        self.assertIsNotNone(line, statuses)
        for role in ("bass", "rhythm", "harmony", "drums"):
            self.assertIn(role, line)
        self.assertIn("tracks 2-5", line)
        for track in range(1, 5):
            self.assertTrue(
                wait_for(lambda t=track: bool(self.live.tracks[t]["clips"])),
                f"nothing landed on track {track + 1}")

    def test_the_device_writes_a_track_through_its_node_script(self):
        outlet, statuses = self.run_device("1")     # bass, one part
        self.assertTrue(any("notes" in s and "track 2" in s for s in statuses), statuses)
        self.assertTrue(any(item[0] == "tracks" for item in outlet if item),
                        "no menu items sent")
        self.assertTrue(any(item[0] == "target-tracks" for item in outlet if item),
                        "no target menu items sent")
        self.assertTrue(any(item[0] == "target-tracks" and "(new track)" in str(item)
                            for item in outlet if item),
                        "target menu missing (new track) option")
        self.assertTrue(any("Voice" in str(item) for item in outlet), "track names not sent")
        self.assertTrue(wait_for_notes(self.live, 1, 0, at_least=9),
                        "nothing landed in Live")
        self.assertGreater(len(self.live.tracks[1]["clips"][0]["notes"]), 8)


if __name__ == "__main__":
    unittest.main()
