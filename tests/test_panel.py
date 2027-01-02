"""The panels show what the chosen tool uses, keep a log, and say what fields mean."""
import importlib.util
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_spec = importlib.util.spec_from_file_location(
    "make_device", os.path.join(ROOT, "device", "make_device.py"))
make_device = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_device)

LIVE_HEIGHT = 169       # Live's device view is this tall and does not scroll
LOG = ("obj-status", "obj-status-2", "obj-status-3")


def node(script):
    env = dict(os.environ, NODE_PATH=os.path.join(ROOT, "device", "test"))
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True,
                            text=True, env=env, timeout=60, check=True)
    return json.loads(result.stdout)


def boxes(build):
    return {b["box"]["id"]: b["box"] for b in build()["patcher"]["boxes"]}


def overlap(a, b):
    ax, ay, aw, ah = a["presentation_rect"]
    bx, by, bw, bh = b["presentation_rect"]
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


class Layout(unittest.TestCase):
    def test_everything_on_the_panel_fits_in_lives_device_view(self):
        for build in (make_device.patcher, make_device.everything_patcher):
            width = build()["patcher"]["devicewidth"]
            for name, box in boxes(build).items():
                if "presentation_rect" in box:
                    x, y, w, h = box["presentation_rect"]
                    self.assertLessEqual(y + h, LIVE_HEIGHT, name)
                    self.assertLessEqual(x + w, width, name)

    def test_the_log_has_three_lines_with_the_newest_on_top(self):
        for build in (make_device.patcher, make_device.everything_patcher):
            found = boxes(build)
            tops = [found[name]["presentation_rect"][1] for name in LOG]
            self.assertEqual(tops, sorted(set(tops)))

    def test_the_quick_start_is_on_the_panel(self):
        for build in (make_device.patcher, make_device.everything_patcher):
            found = boxes(build)
            steps = [b["text"] for name, b in found.items() if name.startswith("obj-step-")]
            self.assertGreaterEqual(len(steps), 3)
            self.assertIn("WRITE", " ".join(steps))
            self.assertNotIn("obj-help", found)

    def test_the_source_menu_sends_the_track_and_not_its_place_in_the_menu(self):
        sources = [line["patchline"]["source"] for line in make_device.patcher()["patcher"]["lines"]
                   if line["patchline"]["destination"][0] == "obj-pre-src"]
        self.assertEqual(sources, [["obj-src", 1]])

    def test_humppa_panel_controls_do_not_overlap(self):
        found = boxes(make_device.patcher)
        visible = [n for n, b in found.items() if "presentation_rect" in b]
        for i, a in enumerate(visible):
            for b in visible[i + 1:]:
                self.assertFalse(overlap(found[a], found[b]), f"Humppa: {a} over {b}")
        for menu_id in ("obj-src", "obj-tgt", "obj-slot", "obj-role",
                        "obj-inst", "obj-style", "obj-feel", "obj-explore"):
            self.assertEqual(found[menu_id]["maxclass"], "umenu", menu_id)


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class ByTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.views = node(
            "const m = require('./device/everything.js'); const out = {};"
            "for (const t of m.TOOLS) out[t] = m.view(t);"
            "process.stdout.write(JSON.stringify(out)); process.exit(0);")

    def test_a_tool_shows_exactly_the_fields_its_command_reads(self):
        """Watch commandFor read the settings: nothing it reads may be hidden."""
        read = node(
            "const m = require('./device/everything.js'); const out = {};"
            "const full = {humppa:'~/h', ableton:'~/a', imagine:'~/i', python:'p', uv:'u',"
            " source:1, target:2, slot:1, key:'C', scale:'major', progression:'I', clips:'',"
            " timeSignature:'4/4', style:'rock'};"
            "for (const tool of m.TOOLS) { const seen = new Set();"
            " m.commandFor(new Proxy({...full, tool}, {get(t, k) { seen.add(k); return t[k]; }}));"
            " seen.delete('tool'); out[tool] = [...seen].map((k) =>"
            " k === 'timeSignature' ? 'time-signature' : k); }"
            "process.stdout.write(JSON.stringify(out)); process.exit(0);")
        fields = {name for name, *_ in make_device.FIELDS} | {"launch"}
        auto_resolved = {"humppa", "ableton", "imagine", "python", "uv"}
        for tool, view in self.views.items():
            shown = {name[4:] for name in view["show"]} & fields
            # imagine takes no clip, and engine folders/binaries are auto-resolved
            wanted = (set(read[tool]) - auto_resolved
                      - ({"target", "slot"} if tool.startswith("imagine") else set()))
            self.assertEqual(shown - {"tool"}, wanted, tool)

    def test_every_view_hides_the_rest_and_nothing_visible_overlaps(self):
        found = boxes(make_device.everything_patcher)
        always = [n for n, b in found.items() if "presentation_rect" in b]
        for tool, view in self.views.items():
            self.assertEqual(set(view["show"]) & set(view["hide"]), set())
            for name in view["show"] + view["hide"]:
                self.assertEqual(found[name]["varname"], name)
            seen = [n for n in always if n not in view["hide"]]
            for i, a in enumerate(seen):
                for b in seen[i + 1:]:
                    self.assertFalse(overlap(found[a], found[b]), f"{tool}: {a} over {b}")

    def test_the_panel_opens_on_the_first_tools_view(self):
        """Before the engine answers, the file itself must not show overlapping fields."""
        hidden = {n for n, b in boxes(make_device.everything_patcher).items() if b.get("hidden")}
        self.assertEqual(hidden, set(self.views[make_device.TOOLS[0]]["hide"]))

    def test_picking_a_tool_redraws_the_panel(self):
        sent = node(
            "const max = require('max-api'); require('./device/everything.js');"
            "max.handlers.tool(4);"
            "process.stdout.write(JSON.stringify(max.out)); process.exit(0);")
        self.assertIn(["panel", "script", "show", "obj-style"], sent)
        self.assertIn(["panel", "script", "hide", "obj-key"], sent)

    def test_a_value_in_a_hidden_field_does_not_stop_a_press(self):
        built, refused = node(
            "const m = require('./device/everything.js');"
            "const s = {ableton:'~/a', uv:'uv', target:2, slot:1, key:'-x', timeSignature:''};"
            "process.stdout.write(JSON.stringify([m.commandFor({...s, tool:'ableton: drums'}),"
            "m.commandFor({...s, tool:'ableton: drums', timeSignature:'-x'})])); process.exit(0);")
        self.assertNotIn("error", built)
        self.assertIn("time-signature", refused["error"])


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Log(unittest.TestCase):
    def test_the_newest_line_pushes_the_others_down_and_repeats_are_folded(self):
        sent = node(
            "const p = require('./device/panel.js'); const out = [];"
            "const say = p.log((...a) => out.push(a));"
            "['a', 'b', 'b', 'c', 'd'].forEach(say);"
            "process.stdout.write(JSON.stringify(out.slice(-3)));")
        self.assertEqual(sorted(sent), [["status", "d"], ["status-2", "c"], ["status-3", "b"]])

    def test_the_target_is_named_once_the_set_has_been_read(self):
        said = node(
            "const p = require('./device/panel.js'); const t = [{name:'Voice'}, {name:'Bass'}];"
            "process.stdout.write(JSON.stringify([p.targetName([], 2), p.targetName(t, 2),"
            "p.targetName(t, 3)]));")
        self.assertEqual(said, ["", "Bass", "(new track)"])

    def test_the_source_is_read_from_the_menus_text(self):
        for sent in ("3, 'Keys'", "'3 Keys'", "3"):
            args = node("const max = require('max-api'); const m = require('./device/band.js');"
                        f"max.handlers.source({sent});"
                        "process.stdout.write(JSON.stringify(m.settings)); process.exit(0);")
            self.assertEqual(args["source"], 3)

    def test_target_and_slot_parse_menu_text(self):
        for sent, expected in (("'3 Guitar'", 3), ("'5 (new track)'", 5), ("2", 2)):
            args = node("const max = require('max-api'); const m = require('./device/band.js');"
                        f"max.handlers.target({sent}); max.handlers.slot({sent});"
                        "process.stdout.write(JSON.stringify(m.settings)); process.exit(0);")
            self.assertEqual(args["target"], expected)
            self.assertEqual(args["slot"], expected)


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Launch(unittest.TestCase):
    """What band.js would run, and what it says when the answer comes back."""

    def press(self, presses, answer):
        return node(
            "const cp = require('child_process'); const ran = [];"
            "cp.execFile = (program, args, options, done) => { ran.push(args);"
            f" done(null, args[0] === '-c' ? '' : {json.dumps(json.dumps(answer))}, ''); }};"
            "const max = require('max-api'); require('./device/band.js');"
            f"{presses} max.handlers.write();"
            "process.stdout.write(JSON.stringify([ran[ran.length - 1], max.out]));"
            "process.exit(0);")

    def test_the_switch_launches_what_was_written(self):
        answer = {"ok": False, "error": "x"}
        self.assertNotIn("--fire", self.press("", answer)[0])
        self.assertIn("--fire", self.press("max.handlers.launch(1);", answer)[0])
        self.assertNotIn("--fire", self.press(
            "max.handlers.launch(1); max.handlers.launch(0);", answer)[0])

    def test_everything_launches_too_and_only_with_humppa(self):
        band, chords = node(
            "const m = require('./device/everything.js');"
            "const s = {humppa: '~/h', ableton: '~/a', target: 2, slot: 1, launch: true};"
            "process.stdout.write(JSON.stringify(['humppa: band', 'ableton: chords'].map("
            "(tool) => m.commandFor({...s, tool}).args))); process.exit(0);")
        self.assertIn("--fire", band)
        self.assertNotIn("--fire", chords)

    def test_the_log_names_the_take(self):
        _, out = self.press("", {"ok": True, "role": "band", "take": "strut", "parts": [],
                                 "written": [{"track": 2, "slot": 3}], "clashes": []})
        self.assertTrue(any("strut" in str(line) and "slot 3" in str(line) for line in out), out)

    def test_the_everything_panel_says_it_in_words_too(self):
        """humppa answers in json; a person reads the log."""
        for answer, word in (({"ok": True, "role": "band", "take": "strut", "parts": [],
                               "written": [{"track": 2, "slot": 3}], "clashes": []}, "strut"),
                             ({"ok": False, "error": "no MIDI notes to read"}, "no MIDI notes")):
            code = "null" if answer["ok"] else "new Error('exit 1')"
            out = node(
                "const cp = require('child_process');"
                "cp.execFile = (program, args, options, done) =>"
                f" (args[0] === '-c' ? done(null, '', '') : done({code}, "
                f"{json.dumps(json.dumps(answer))}, ''));"
                "const max = require('max-api'); require('./device/everything.js');"
                "max.handlers.write();"
                "process.stdout.write(JSON.stringify(max.out)); process.exit(0);")
            top = [line[1] for line in out if line[0] == "status"][-1]
            self.assertIn(word, top)
            self.assertNotIn("{", top)

    def test_a_tool_that_fails_in_plain_words_still_says_failed(self):
        said = node("const p = require('./device/panel.js'); process.stdout.write(JSON.stringify(["
                    "p.reply('no such preset', new Error('exit 1')),"
                    "p.reply('', new Error('timed out')), p.reply('wrote 8 chords', null)]));")
        self.assertEqual(said, ["failed: no such preset", "failed: timed out", "wrote 8 chords"])

    def test_an_untouched_instrument_menu_shows_what_it_does(self):
        items = [item for item in boxes(make_device.patcher)["obj-inst"]["items"] if item != ","]
        self.assertEqual(items[0], "auto")
        answer = {"ok": False, "error": "x"}
        role = "max.handlers.role(1);"
        self.assertNotIn("--instrument", self.press(role, answer)[0])
        ran = self.press(role + f"max.handlers.instrument({items.index('strings')});", answer)[0]
        self.assertEqual(ran[ran.index("--instrument") + 1], "strings")
        back = self.press(role + "max.handlers.instrument(3); max.handlers.instrument(0);", answer)
        self.assertNotIn("--instrument", back[0])


class Install(unittest.TestCase):
    def test_the_install_notes_copy_every_script_the_devices_need(self):
        for path in ("docs/install-everything.md", "README.md"):
            with open(os.path.join(ROOT, path)) as handle:
                self.assertIn("panel.js", handle.read(), path)


if __name__ == "__main__":
    unittest.main()
