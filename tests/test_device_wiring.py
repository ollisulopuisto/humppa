"""Every wire in a device has to be a wire.

`_line(...)` returns a patchline and `_box(...)` returns a box, and both are just
dicts, so a patchline appended to the `boxes` list looks fine to Python and is
not a connection at all: a reader skips it, and the panel ships with its buttons
dead. That is what happened to the everything device, so these tests check the
generated patchers and the generated files, not the intention.

They also check the two first-run promises the panels make: every button is
wired to something, and no field defaults to a folder that only exists on one
machine.
"""
import importlib.util
import json
import os
import struct
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_spec = importlib.util.spec_from_file_location(
    "make_device", os.path.join(ROOT, "device", "make_device.py"))
make_device = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_device)

# Every panel needs these: the buttons, the load wire, and the node's two ends.
REQUIRED = [
    ("obj-write", "obj-pre-write"),
    ("obj-pre-write", "obj-node"),
    ("obj-refresh", "obj-pre-refresh"),
    ("obj-pre-refresh", "obj-node"),
    ("obj-this", "obj-pre-load"),
    ("obj-pre-load", "obj-node"),
    ("obj-node", "obj-route-out"),
    ("obj-route-out", "obj-set"),
    ("obj-set", "obj-status"),
    ("obj-midiin", "obj-midiout"),
]


def patcher_inside(blob: bytes) -> dict:
    """The patcher JSON inside a .amxd, read the way Max reads it."""
    i = 12
    while i < len(blob):
        tag = blob[i:i + 4]
        length = struct.unpack("<I", blob[i + 4:i + 8])[0]
        if tag == b"ptch":
            bundle = blob[i + 8:i + 8 + length]
            _, _, directory = struct.unpack(">III", bundle[4:16])
            listing = bundle[directory:]
            end = struct.unpack(">I", listing[4:8])[0]
            j = 8
            while j < end:
                size = struct.unpack(">I", listing[j + 4:j + 8])[0]
                body, k, fields = listing[j + 8:j + size], 0, {}
                while k < len(body):
                    inner = body[k:k + 4]
                    inner_len = struct.unpack(">I", body[k + 4:k + 8])[0]
                    fields[inner] = body[k + 8:k + inner_len]
                    k += inner_len
                offset = struct.unpack(">I", fields[b"of32"])[0]
                length_field = struct.unpack(">I", fields[b"sz32"])[0]
                name = fields[b"fnam"].rstrip(b"\0").decode()
                if name.endswith(".amxd"):
                    return json.loads(bundle[offset:offset + length_field].rstrip(b"\0"))
                j += size
        i += 8 + length
    raise AssertionError("no ptch chunk")


class Wiring(unittest.TestCase):
    def check(self, patcher: dict, name: str) -> None:
        boxes = patcher["boxes"]
        lines = patcher["lines"]
        self.assertEqual([b for b in boxes if "patchline" in b], [],
                         f"{name}: a wire was put in `boxes`, where nothing reads it")
        pairs = {(line["patchline"]["source"][0], line["patchline"]["destination"][0])
                 for line in lines}
        for pair in REQUIRED:
            self.assertIn(pair, pairs, f"{name}: {pair[0]} is not wired to {pair[1]}")
        ids = {box["box"]["id"] for box in boxes}
        dangling = {end for pair in pairs for end in pair} - ids
        self.assertEqual(dangling, set(), f"{name}: wires point at boxes that are not there")
        box_map = {box["box"]["id"]: box["box"] for box in boxes}
        for line in lines:
            src_id, src_outlet = line["patchline"]["source"]
            self.assertLess(
                src_outlet, box_map[src_id]["numoutlets"],
                f"{name}: {src_id} outlet {src_outlet} exceeds "
                f"numoutlets ({box_map[src_id]['numoutlets']})")
        for box in boxes:
            mclass = box["box"]["maxclass"]
            self.assertNotIn(mclass, ("textedit", "live.textedit"),
                             f"{name}: {box['box']['id']} is a textedit box")
            if mclass in ("live.button", "live.menu", "live.numbox",
                          "live.textedit", "live.thisdevice", "live.toggle",
                          "umenu", "number", "textedit"):
                self.assertTrue(any(pair[0] == box["box"]["id"] for pair in pairs),
                                f"{name}: {box['box']['id']} goes nowhere")
            self.assertNotEqual(mclass, "live.thisdevice",
                                f"{name}: live.thisdevice must be a newobj")

    def test_the_humppa_device_is_wired(self):
        self.check(make_device.patcher()["patcher"], "Humppa")

    def test_the_everything_device_is_wired(self):
        self.check(make_device.everything_patcher()["patcher"], "HumppaEverything")

    def test_the_shipped_files_carry_the_wires(self):
        """The artifacts on disk are what a user installs, so they are checked too."""
        for name in ("Humppa", "HumppaEverything"):
            with open(os.path.join(ROOT, "device", f"{name}.maxpat")) as handle:
                self.check(json.load(handle)["patcher"], f"{name}.maxpat")
            with open(os.path.join(ROOT, "device", f"{name}.amxd"), "rb") as handle:
                self.check(patcher_inside(handle.read())["patcher"], f"{name}.amxd")

    def test_no_field_defaults_to_somebody_elses_folder(self):
        """A public device must not name where a private repository lives."""
        for build in (make_device.patcher, make_device.everything_patcher):
            for entry in build()["patcher"]["boxes"]:
                text = str(entry["box"].get("text", ""))
                self.assertNotIn("koodi", text,
                                 f"{entry['box']['id']} names a personal folder")
                self.assertNotIn("Documents", text,
                                 f"{entry['box']['id']} names a personal folder")
