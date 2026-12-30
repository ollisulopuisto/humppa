"""One device over three engines: the panel, the menu and the commands agree.

The everything device does not arrange or generate anything. It collects the
choices, runs one command in one repository, and reports what came back, so the
thing worth testing without Live is that the right command is built for the
right tool: humppa's own live command, the ableton tools through uv into the
clip the panel names, and imagine-music's own entry point.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _read(path):
    with open(os.path.join(ROOT, path)) as handle:
        return handle.read()


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class EverythingDevice(unittest.TestCase):
    def command(self, settings):
        script = ("const m = require('./device/everything.js');"
                  "process.stdout.write(JSON.stringify(m.commandFor("
                  + json.dumps(settings) + ")));")
        env = dict(os.environ, NODE_PATH=os.path.join(ROOT, "device", "test"))
        result = subprocess.run(   # noqa: PLW1510  the return code is checked below
            ["node", "-e", script], cwd=ROOT, capture_output=True, text=True,
            env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout)

    def test_the_menu_and_the_script_agree(self):
        """The menu sends an index, so the panel's list and the script's must match."""
        block = re.search(r"TOOLS = \[(.*?)\]", _read("device/make_device.py"), re.S).group(1)
        menu = re.findall(r'"([^"]+)"', block)
        script = re.search(r"const TOOLS = \[(.*?)\];",
                           _read("device/everything.js"), re.S).group(1)
        listed = re.findall(r"'([^']+)'", script)
        self.assertEqual(listed, menu)
        self.assertEqual(listed[0], "humppa: band", "the menu starts on humppa")

    def test_humppa_band_runs_the_live_command_for_the_whole_band(self):
        built = self.command({"tool": "humppa: band", "source": 1, "target": 2,
                              "slot": 3, "humppa": "~/h", "python": "python3"})
        self.assertEqual(built["program"], "python3")
        self.assertEqual(built["args"][:6],
                         ["-m", "humppa", "live", "--role", "band", "--from-track"])
        self.assertIn("--to-track", built["args"])
        self.assertIn("--slot", built["args"])
        self.assertTrue(built["cwd"].endswith("/h"), built["cwd"])

    def test_the_strings_tool_asks_for_the_section(self):
        built = self.command({"tool": "humppa: strings", "source": 1, "target": 2,
                              "slot": 1, "humppa": "~/h", "python": "python3"})
        self.assertIn("harmony", built["args"])
        self.assertIn("strings", built["args"])

    def test_chords_go_through_uv_into_the_clip_the_panel_names(self):
        built = self.command({"tool": "ableton: chords", "source": 1, "target": 4,
                              "slot": 2, "key": "Bb", "scale": "major",
                              "progression": "I IV V vi", "ableton": "~/a", "uv": "uv"})
        self.assertEqual(built["program"], "uv")
        self.assertEqual(built["args"][:2], ["run", "ableton_ui.py"])
        self.assertIn("chords", built["args"])
        self.assertIn("Bb", built["args"])
        self.assertIn("I IV V vi", built["args"])
        self.assertIn("4:2", built["args"])
        self.assertTrue(built["cwd"].endswith("/a"), built["cwd"])

    def test_drums_carry_the_metre_and_the_style(self):
        built = self.command({"tool": "ableton: drums", "source": 1, "target": 3,
                              "slot": 1, "timeSignature": "7/8",
                              "style": "prog_metal_7_8", "ableton": "~/a", "uv": "uv"})
        self.assertIn("drums", built["args"])
        self.assertIn("7/8", built["args"])
        self.assertIn("prog_metal_7_8", built["args"])
        self.assertIn("3:1", built["args"])

    def test_reharmonize_asks_for_the_alternatives(self):
        built = self.command({"tool": "ableton: reharmonize", "source": 1, "target": 2,
                              "slot": 1, "key": "C", "scale": "minor",
                              "progression": "i VI III VII", "ableton": "~/a", "uv": "uv"})
        self.assertIn("--reharmonize", built["args"])
        self.assertIn("2:1", built["args"])

    def test_imagine_runs_its_own_entry_point(self):
        built = self.command({"tool": "imagine: generate", "source": 1, "target": 2,
                              "slot": 1, "imagine": "~/m", "uv": "uv"})
        self.assertEqual(built["args"][:2], ["run", "imagine-music.py"])
        self.assertTrue(built["cwd"].endswith("/m"), built["cwd"])

    def test_the_panel_says_ready_when_the_set_opens(self):
        """The patcher sends load on open; without a handler the status never moves."""
        script = ("const maxAPI = require('max-api'); require('./device/everything.js');"
                  "maxAPI.handlers.load();"
                  "process.stdout.write(JSON.stringify(maxAPI.out));")
        env = dict(os.environ, NODE_PATH=os.path.join(ROOT, "device", "test"))
        result = subprocess.run(   # noqa: PLW1510  the return code is checked below
            ["node", "-e", script], cwd=ROOT, capture_output=True, text=True,
            env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        said = " ".join(str(part) for item in json.loads(result.stdout) for part in item)
        self.assertIn("ready", said)

    def test_changing_the_interpreter_field_is_not_ignored(self):
        """A field that looks editable and does nothing is the worst kind."""
        script = ("const maxAPI = require('max-api');"
                  "const m = require('./device/everything.js');"
                  "maxAPI.handlers.python('/opt/bin/python-one');"
                  "maxAPI.handlers.uv('/opt/bin/uv-one');"
                  "const before = JSON.stringify(m.state());"
                  "maxAPI.handlers.python('/opt/bin/python-two');"
                  "maxAPI.handlers.uv('/opt/bin/uv-two');"
                  "process.stdout.write(before + '|' + JSON.stringify(m.state()));")
        env = dict(os.environ, NODE_PATH=os.path.join(ROOT, "device", "test"))
        result = subprocess.run(   # noqa: PLW1510  the return code is checked below
            ["node", "-e", script], cwd=ROOT, capture_output=True, text=True,
            env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        before, after = result.stdout.split("|")
        self.assertEqual(json.loads(before)["settings"]["python"], "/opt/bin/python-one")
        self.assertEqual(json.loads(after)["settings"]["python"], "/opt/bin/python-two")
        self.assertIsNone(json.loads(after)["resolvedPython"],
                          "the resolved interpreter survived a field change")

    def test_a_field_that_looks_like_an_option_is_refused(self):
        """execFile removes the shell, but "-x" is still an option to the child."""
        built = self.command({"tool": "ableton: chords", "source": 1, "target": 2,
                              "slot": 1, "progression": "--reharmonize",
                              "ableton": "~/a", "uv": "uv"})
        self.assertIn("error", built)
        self.assertIn("progression", built["error"])

    def test_a_missing_folder_is_named_rather_than_guessed(self):
        built = self.command({"tool": "ableton: drums", "source": 1, "target": 2,
                              "slot": 1, "ableton": "", "uv": "uv"})
        self.assertIn("error", built)
        self.assertIn("ableton", built["error"])

    def test_harmonize_uses_its_own_field_and_not_a_leftover_progression(self):
        built = self.command({"tool": "ableton: harmonize", "source": 1, "target": 2,
                              "slot": 1, "progression": "Am F C G", "clips": "1:1,2:2",
                              "ableton": "~/a", "uv": "uv"})
        self.assertNotIn("--progression", built["args"])
        self.assertIn("--harmonize", built["args"])
        self.assertIn("1:1,2:2", built["args"])

    def test_the_device_container_carries_the_panel(self):
        """The .amxd is built by make_device.py; it has to be the panel, not a stub."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "make_device", os.path.join(ROOT, "device", "make_device.py"))
        make_device = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_device)
        blob = (make_device.HERE / "HumppaEverything.amxd").read_bytes()
        said = make_device.verify(blob)
        self.assertIn("HumppaEverything.amxd", said)
        self.assertGreater(len(blob), 10000)
