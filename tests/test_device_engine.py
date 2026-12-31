"""The engine has to start when Live loads the device, and the panel has to say so.

Loaded from Live, a Max for Live device does not run from the folder it was
installed in: Max works from its own copy of the patch, so a bare
`node.script band.js` can resolve to nothing there and the Node process never
loads. Opening the device with Edit in Max hides the fault, because then the
patch is the file in the User Library and that folder is searched. So the
device names its install folder as a search path, and the panel says when the
engine did not start instead of sitting on "waiting for Live" for ever, which is
what it does when nothing is running to answer it.
"""
import importlib.util
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_device_wiring import patcher_inside

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_spec = importlib.util.spec_from_file_location(
    "make_device", os.path.join(ROOT, "device", "make_device.py"))
make_device = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_device)

INSTALL_FOLDER = "~/Music/Ableton/User Library"
# where the scripts are when the package is unzipped or linked and nothing is copied
PACKAGE_FOLDER = INSTALL_FOLDER + "/humppa/device"

# The engine's own report, and the clock that notices its silence.
WIRES = [
    ("obj-node", "obj-engine", 1),          # the node's right outlet: lifecycle
    ("obj-engine", "obj-engine-ok", 0),     # loadend: it is up
    ("obj-engine-ok", "obj-wait", 0),       # so the "never started" clock stops
    ("obj-engine", "obj-engine-bang", 1),   # terminated: it went down
    ("obj-engine-bang", "obj-engine-stopped", 0),
    ("obj-engine-stopped", "obj-status", 0),
    ("obj-engine", "obj-print", 2),         # everything else still prints
    ("obj-this", "obj-wait", 0),            # the device loads: start the clock
    ("obj-wait", "obj-late", 0),
    ("obj-late", "obj-status", 0),
]


class PanelDefaults(unittest.TestCase):
    def test_an_untouched_role_menu_writes_the_role_it_shows(self):
        shown = boxes(make_device.patcher()["patcher"])["obj-role"]["items"][0]
        with open(os.path.join(ROOT, "device", "band.js")) as handle:
            assumed = re.search(r"^    role: '(\w+)',$", handle.read(), re.MULTILINE)
        self.assertEqual(assumed.group(1), shown)


def boxes(patcher):
    return {box["box"]["id"]: box["box"] for box in patcher["boxes"]}


def wires(patcher):
    return {(line["patchline"]["source"][0], line["patchline"]["destination"][0],
             line["patchline"]["source"][1]) for line in patcher["lines"]}


class EngineStart(unittest.TestCase):
    def check(self, patcher, name):
        found = boxes(patcher)
        drawn = wires(patcher)
        for source, destination, outlet in WIRES:
            self.assertIn((source, destination, outlet), drawn,
                          f"{name}: {source} outlet {outlet} is not wired to {destination}")
        declares = [box.get("text", "") for box in found.values()
                    if str(box.get("text", "")).startswith("declare path")]
        self.assertTrue(any(INSTALL_FOLDER in text for text in declares),
                        f"{name}: nothing puts {INSTALL_FOLDER} on the search path, "
                        f"so band.js is found only when the patch folder is searched "
                        f"(the Max editor), not when Live loads the device")
        self.assertIn(f'declare path "{PACKAGE_FOLDER}"', declares,
                      f"{name}: a device dragged out of the package cannot find its script")
        for late in ("obj-late", "obj-engine-stopped"):
            self.assertIn("Edit in Max", found[late].get("text", ""),
                          f"{name}: {late} does not say where the reason is")

    def test_the_humppa_device_starts_its_engine(self):
        self.check(make_device.patcher()["patcher"], "Humppa")

    def test_the_everything_device_starts_its_engine(self):
        self.check(make_device.everything_patcher()["patcher"], "HumppaEverything")

    def test_the_shipped_devices_start_their_engine(self):
        for name in ("Humppa", "HumppaEverything"):
            with open(os.path.join(ROOT, "device", f"{name}.maxpat")) as handle:
                self.check(json.load(handle)["patcher"], f"{name}.maxpat")
            with open(os.path.join(ROOT, "device", f"{name}.amxd"), "rb") as handle:
                self.check(patcher_inside(handle.read())["patcher"], f"{name}.amxd")


if __name__ == "__main__":
    unittest.main()
