"""Build Humppa.maxpat and Humppa.amxd from one description.

The .amxd container is: 12-byte header ("ampf" + length + device kind), a "meta"
chunk, then a "ptch" chunk holding an mx@c bundle whose first file is the
patcher JSON. Outer chunk lengths are little-endian, bundle lengths big-endian.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "Humppa"
MDAT = bytes.fromhex("df781620")


def _box(box_id, maxclass, rect, presentation_rect=None, **attrs):
    box = {
        "id": box_id,
        "maxclass": maxclass,
        "numinlets": attrs.pop("numinlets", 1),
        "numoutlets": attrs.pop("numoutlets", 0),
        "outlettype": attrs.pop("outlettype", []),
        "patching_rect": rect,
    }
    if presentation_rect is not None:
        box["presentation"] = 1
        box["presentation_rect"] = presentation_rect
    box.update(attrs)
    return {"box": box}


def _line(source, destination, outlet=0, inlet=0):
    return {"patchline": {"source": [source, outlet], "destination": [destination, inlet]}}


def patcher() -> dict:
    boxes = [
        _box("obj-title", "comment", [10.0, 10.0, 200.0, 18.0], [8.0, 6.0, 240.0, 18.0],
             text="HUMPPA", fontsize=13.0),
        _box("obj-src-label", "comment", [10.0, 40.0, 90.0, 16.0], [8.0, 30.0, 70.0, 16.0],
             text="source track"),
        _box("obj-src", "live.menu", [100.0, 38.0, 160.0, 20.0], [82.0, 28.0, 168.0, 20.0],
             parameter_enable=0, numoutlets=1, outlettype=[""],
             items=["1"]),
        _box("obj-role-label", "comment", [10.0, 66.0, 60.0, 16.0], [8.0, 56.0, 70.0, 16.0],
             text="role"),
        _box("obj-role", "live.menu", [100.0, 64.0, 160.0, 20.0], [82.0, 54.0, 168.0, 20.0],
             parameter_enable=0, numoutlets=1, outlettype=[""],
             items=["band", "bass", "rhythm", "harmony", "melody", "drums"]),
        _box("obj-inst-label", "comment", [10.0, 92.0, 60.0, 16.0], [8.0, 82.0, 70.0, 16.0],
             text="instrument"),
        _box("obj-inst", "live.menu", [100.0, 90.0, 160.0, 20.0], [82.0, 80.0, 168.0, 20.0],
             parameter_enable=0, numoutlets=1, outlettype=[""],
             items=["electric-guitar", "acoustic-guitar", "electric-bass",
                    "drum-kit", "percussion", "piano", "electric-piano",
                    "organ", "strings", "brass"]),
        _box("obj-style-label", "comment", [10.0, 118.0, 60.0, 16.0], [8.0, 108.0, 70.0, 16.0],
             text="style"),
        _box("obj-style", "live.menu", [100.0, 116.0, 160.0, 20.0], [82.0, 106.0, 168.0, 20.0],
             parameter_enable=0, numoutlets=1, outlettype=[""],
             items=["auto", "heavy", "sparse", "stabs", "strummed", "picked",
                    "driving", "walking", "rock", "halftime", "busy", "shaker",
                    "tambourine", "comp", "broken", "pad", "swell", "line"]),
        _box("obj-tgt-label", "comment", [10.0, 144.0, 60.0, 16.0], [8.0, 134.0, 70.0, 16.0],
             text="target track"),
        _box("obj-tgt", "live.numbox", [100.0, 142.0, 60.0, 18.0], [82.0, 132.0, 60.0, 18.0],
             parameter_enable=0, numoutlets=1, outlettype=[""],
             minimum=1.0, maximum=99.0, value=2.0),
        _box("obj-slot-label", "comment", [170.0, 144.0, 40.0, 16.0], [152.0, 134.0, 30.0, 16.0],
             text="slot"),
        _box("obj-slot", "live.numbox", [210.0, 142.0, 50.0, 18.0], [186.0, 132.0, 64.0, 18.0],
             parameter_enable=0, numoutlets=1, outlettype=[""],
             minimum=1.0, maximum=16.0, value=1.0),
        _box("obj-write", "live.button", [10.0, 176.0, 60.0, 20.0], [8.0, 162.0, 60.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-write-label", "comment", [80.0, 176.0, 80.0, 16.0], [72.0, 166.0, 80.0, 16.0],
             text="WRITE", fontsize=12.0),
        _box("obj-refresh", "live.button", [170.0, 176.0, 30.0, 20.0], [168.0, 162.0, 30.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-refresh-label", "comment", [205.0, 176.0, 60.0, 16.0],
             [200.0, 166.0, 60.0, 16.0], text="refresh"),
        _box("obj-help", "live.button", [250.0, 176.0, 30.0, 20.0],
             [236.0, 162.0, 30.0, 24.0], parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-help-label", "comment", [285.0, 176.0, 60.0, 16.0],
             [270.0, 166.0, 60.0, 16.0], text="help"),
        _box("obj-pre-help", "newobj", [310.0, 296.0, 90.0, 18.0], text="prepend help"),
        _box("obj-status", "comment", [10.0, 206.0, 400.0, 16.0], [8.0, 196.0, 240.0, 16.0],
             text="waiting for Live"),
        _box("obj-folder-label", "comment", [10.0, 226.0, 40.0, 16.0], [8.0, 216.0, 40.0, 16.0],
             text="folder"),
        _box("obj-folder", "live.textedit", [60.0, 224.0, 260.0, 18.0],
             [50.0, 214.0, 198.0, 18.0], parameter_enable=0, numoutlets=1, outlettype=[""],
             text="~/Music/Ableton/User Library/humppa"),
        _box("obj-python-label", "comment", [10.0, 246.0, 40.0, 16.0], [8.0, 236.0, 40.0, 16.0],
             text="python"),
        _box("obj-python", "live.textedit", [60.0, 244.0, 120.0, 18.0],
             [50.0, 234.0, 100.0, 18.0], parameter_enable=0, numoutlets=1, outlettype=[""],
             text="python3"),
        _box("obj-pre-src", "newobj", [10.0, 206.0, 90.0, 18.0], text="prepend source"),
        _box("obj-pre-role", "newobj", [110.0, 206.0, 90.0, 18.0], text="prepend role"),
        _box("obj-pre-inst", "newobj", [210.0, 206.0, 90.0, 18.0], text="prepend instrument"),
        _box("obj-pre-tgt", "newobj", [310.0, 206.0, 90.0, 18.0], text="prepend target"),
        _box("obj-pre-slot", "newobj", [410.0, 206.0, 90.0, 18.0], text="prepend slot"),
        _box("obj-pre-write", "newobj", [10.0, 236.0, 90.0, 18.0], text="prepend write"),
        _box("obj-pre-refresh", "newobj", [110.0, 236.0, 90.0, 18.0], text="prepend refresh"),
        _box("obj-pre-load", "newobj", [210.0, 236.0, 90.0, 18.0], text="prepend load"),
        _box("obj-pre-style", "newobj", [10.0, 296.0, 90.0, 18.0], text="prepend style"),
        _box("obj-pre-folder", "newobj", [310.0, 266.0, 90.0, 18.0], text="prepend folder"),
        _box("obj-pre-python", "newobj", [410.0, 266.0, 90.0, 18.0], text="prepend python"),
        _box("obj-set", "newobj", [310.0, 236.0, 70.0, 18.0], text="prepend set"),
        _box("obj-this", "live.thisdevice", [10.0, 266.0, 90.0, 18.0],
             numoutlets=1, outlettype=[""]),
        _box("obj-node", "newobj", [110.0, 266.0, 220.0, 18.0],
             text="node.script band.js @autostart 1",
             numinlets=1, numoutlets=2, outlettype=["", ""]),
    ]
    lines = [
        _line("obj-src", "obj-pre-src"),
        _line("obj-role", "obj-pre-role"),
        _line("obj-inst", "obj-pre-inst"),
        _line("obj-tgt", "obj-pre-tgt"),
        _line("obj-slot", "obj-pre-slot"),
        _line("obj-write", "obj-pre-write"),
        _line("obj-refresh", "obj-pre-refresh"),
        _line("obj-help", "obj-pre-help"),
        _line("obj-pre-help", "obj-node"),
        _line("obj-this", "obj-pre-load"),
        _line("obj-pre-src", "obj-node"),
        _line("obj-pre-role", "obj-node"),
        _line("obj-pre-inst", "obj-node"),
        _line("obj-style", "obj-pre-style"),
        _line("obj-pre-style", "obj-node"),
        _line("obj-pre-tgt", "obj-node"),
        _line("obj-pre-slot", "obj-node"),
        _line("obj-pre-write", "obj-node"),
        _line("obj-pre-refresh", "obj-node"),
        _line("obj-pre-load", "obj-node"),
        _line("obj-folder", "obj-pre-folder"),
        _line("obj-python", "obj-pre-python"),
        _line("obj-pre-folder", "obj-node"),
        _line("obj-pre-python", "obj-node"),
        _line("obj-node", "obj-set", outlet=0),
        _line("obj-set", "obj-status"),
        _line("obj-node", "obj-src", outlet=1),
    ]
    return {"patcher": {
        "fileversion": 1,
        "appversion": {"major": 8, "minor": 6, "revision": 2,
                       "architecture": "x64", "modernui": 1},
        "classnamespace": "box",
        "rect": [40.0, 40.0, 520.0, 320.0],
        "openrect": [0.0, 0.0, 0.0, 0.0],
        "bglocked": 0,
        "openinpresentation": 1,
        "default_fontsize": 12.0,
        "default_fontface": 0,
        "default_fontname": "Arial",
        "gridonopen": 1,
        "gridsize": [8.0, 8.0],
        "gridsnaponopen": 1,
        "objectsnaponopen": 1,
        "statusbarvisible": 0,
        "toolbarvisible": 1,
        "boxanimatetime": 500,
        "enablehscroll": 1,
        "enablevscroll": 1,
        "devicewidth": 260.0,
        "deviceheight": 268.0,
        "description": "Reads MIDI tracks in the set and writes a new part back. Rules only.",
        "digest": "",
        "tags": "",
        "style": "",
        "boxes": boxes,
        "lines": lines,
    }}


# ---------------------------------------------------------------- everything
#
# The second device is the same trick over three engines: humppa arranges, the
# ableton tools generate chords and drums, imagine-music generates material.
# Nothing of theirs is in here; the panel runs their own commands.

EVERYTHING = "HumppaEverything"

TOOLS = ["humppa: band", "humppa: strings", "humppa: organ",
         "ableton: chords", "ableton: drums", "ableton: harmonize",
         "ableton: reharmonize", "imagine: generate"]

FIELDS = [
    ("tool", "menu", TOOLS, TOOLS[0]),
    ("source", "numbox", None, 1.0),
    ("target", "numbox", None, 2.0),
    ("slot", "numbox", None, 1.0),
    ("key", "text", None, ""),
    ("scale", "text", None, ""),
    ("progression", "text", None, ""),
    ("clips", "text", None, ""),
    ("time-signature", "text", None, ""),
    ("style", "text", None, ""),
    ("humppa", "text", None, "~/Music/Ableton/User Library/humppa"),
    ("ableton", "text", None, ""),
    ("imagine", "text", None, ""),
    ("python", "text", None, "python3"),
    ("uv", "text", None, "uv"),
]


def everything_patcher() -> dict:
    boxes = [
        _box("obj-title", "comment", [10.0, 8.0, 220.0, 18.0], [8.0, 6.0, 300.0, 18.0],
             text="HUMPPA EVERYTHING", fontsize=13.0),
    ]
    lines = []
    for index, (name, kind, items, value) in enumerate(FIELDS):
        y = 32.0 + index * 24.0
        boxes.append(_box(f"obj-{name}-label", "comment", [10.0, y, 90.0, 16.0],
                          [8.0, y - 2.0, 90.0, 16.0], text=name))
        rect = [104.0, y, 200.0, 20.0]
        present = [100.0, y - 2.0, 210.0, 20.0]
        if kind == "menu":
            boxes.append(_box(f"obj-{name}", "live.menu", rect, present,
                              parameter_enable=0, numoutlets=1, outlettype=[""],
                              items=list(items)))
        elif kind == "numbox":
            boxes.append(_box(f"obj-{name}", "live.numbox", rect, present,
                              parameter_enable=0, numoutlets=1, outlettype=[""],
                              minimum=1.0, maximum=99.0, value=float(value)))
        else:
            boxes.append(_box(f"obj-{name}", "live.textedit", rect, present,
                              parameter_enable=0, numoutlets=1, outlettype=[""],
                              text=str(value)))
        boxes.append(_box(f"obj-pre-{name}", "newobj", [330.0, y, 110.0, 18.0],
                          text=f"prepend {name}"))
        lines.append(_line(f"obj-{name}", f"obj-pre-{name}"))
        lines.append(_line(f"obj-pre-{name}", "obj-node"))

    y = 32.0 + len(FIELDS) * 24.0
    boxes.extend([
        _box("obj-write", "live.button", [10.0, y, 60.0, 20.0], [8.0, y, 60.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-write-label", "comment", [80.0, y, 80.0, 16.0], [72.0, y + 4.0, 80.0, 16.0],
             text="WRITE", fontsize=12.0),
        _box("obj-refresh", "live.button", [170.0, y, 30.0, 20.0],
             [168.0, y, 30.0, 24.0], parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-refresh-label", "comment", [205.0, y, 60.0, 16.0],
             [200.0, y + 4.0, 60.0, 16.0], text="refresh"),
        _box("obj-help", "live.button", [250.0, y, 30.0, 20.0],
             [236.0, y, 30.0, 24.0], parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-help-label", "comment", [285.0, y, 60.0, 16.0],
             [270.0, y + 4.0, 60.0, 16.0], text="help"),
        _box("obj-status", "comment", [10.0, y + 30.0, 400.0, 16.0],
             [8.0, y + 30.0, 300.0, 16.0], text="ready"),
        _box("obj-pre-write", "newobj", [330.0, y, 90.0, 18.0], text="prepend write"),
        _box("obj-pre-refresh", "newobj", [330.0, y + 24.0, 90.0, 18.0],
             text="prepend refresh"),
        _box("obj-pre-help", "newobj", [330.0, y + 48.0, 90.0, 18.0], text="prepend help"),
        _box("obj-pre-load", "newobj", [430.0, y + 24.0, 90.0, 18.0], text="prepend load"),
        _box("obj-set", "newobj", [430.0, y, 70.0, 18.0], text="prepend set"),
        _box("obj-this", "live.thisdevice", [10.0, y + 60.0, 90.0, 18.0],
             numoutlets=1, outlettype=[""]),
        _box("obj-node", "newobj", [330.0, y + 60.0, 220.0, 18.0],
             text="node.script everything.js @autostart 1",
             numinlets=1, numoutlets=2, outlettype=["", ""]),
    ])
    # the wires, in their own list: a patchline in `boxes` is not a connection,
    # it is an entry a reader skips, which is how this panel shipped unconnected
    lines.extend([
        _line("obj-write", "obj-pre-write"),
        _line("obj-refresh", "obj-pre-refresh"),
        _line("obj-help", "obj-pre-help"),
        _line("obj-this", "obj-pre-load"),
        _line("obj-pre-write", "obj-node"),
        _line("obj-pre-refresh", "obj-node"),
        _line("obj-pre-help", "obj-node"),
        _line("obj-pre-load", "obj-node"),
        _line("obj-node", "obj-set", outlet=0),
        _line("obj-set", "obj-status"),
    ])
    return {"patcher": {
        "fileversion": 1,
        "appversion": {"major": 8, "minor": 6, "revision": 2,
                       "architecture": "x64", "modernui": 1},
        "classnamespace": "box",
        "rect": [40.0, 40.0, 560.0, 480.0],
        "openrect": [0.0, 0.0, 0.0, 0.0],
        "bglocked": 0,
        "openinpresentation": 1,
        "default_fontsize": 12.0,
        "default_fontface": 0,
        "default_fontname": "Arial",
        "gridonopen": 1,
        "gridsize": [8.0, 8.0],
        "gridsnaponopen": 1,
        "objectsnaponopen": 1,
        "statusbarvisible": 0,
        "toolbarvisible": 1,
        "boxanimatetime": 500,
        "enablehscroll": 1,
        "enablevscroll": 1,
        "devicewidth": 320.0,
        "deviceheight": y + 100.0,
        "description": "One panel over humppa, the ableton tools and imagine-music.",
        "digest": "",
        "tags": "",
        "style": "",
        "boxes": boxes,
        "lines": lines,
    }}


def _outer(tag: bytes, payload: bytes) -> bytes:
    return tag + struct.pack("<I", len(payload)) + payload


def _inner(tag: bytes, payload: bytes) -> bytes:
    return tag + struct.pack(">I", 8 + len(payload)) + payload


def _padded(name: str) -> bytes:
    raw = name.encode("utf-8")
    return raw + b"\0" * (4 - len(raw) % 4)


def device(patcher_bytes: bytes, name: str = NAME) -> bytes:
    data = patcher_bytes.rstrip(b"\0") + b"\0"
    dire = _inner(b"dire", b"".join([
        _inner(b"type", b"JSON"),
        _inner(b"fnam", _padded(name + ".amxd")),
        _inner(b"sz32", struct.pack(">I", len(data))),
        _inner(b"of32", struct.pack(">I", 16)),
        _inner(b"vers", struct.pack(">I", 0)),
        _inner(b"flag", struct.pack(">I", 17)),
        _inner(b"mdat", MDAT),
    ]))
    bundle = (b"mx@c" + struct.pack(">III", 16, 0, 16 + len(data)) + data +
              _inner(b"dlst", dire))
    head = _outer(b"ampf", b"mmmm") + _outer(b"meta", struct.pack("<I", 7))
    return head + _outer(b"ptch", bundle)


def verify(blob: bytes) -> str:
    """Walk the container the way a reader would, and check the patcher comes back."""
    if blob[:4] != b"ampf":
        raise ValueError("no ampf magic")
    kind = blob[8:12]
    i = 12
    tags = []
    while i < len(blob):
        tag = blob[i:i + 4]
        length = struct.unpack("<I", blob[i + 4:i + 8])[0]
        tags.append(tag.decode("latin-1"))
        if tag == b"ptch":
            bundle = blob[i + 8:i + 8 + length]
            if bundle[:4] != b"mx@c":
                raise ValueError("no mx@c bundle")
            _, _, directory = struct.unpack(">III", bundle[4:16])
            listing = bundle[directory:]
            if listing[:4] != b"dlst":
                raise ValueError("no dlst directory")
            end = struct.unpack(">I", listing[4:8])[0]
            j, files = 8, []
            while j < end:
                size = struct.unpack(">I", listing[j + 4:j + 8])[0]
                fields, k, body = {}, 0, listing[j + 8:j + size]
                while k < len(body):
                    inner_tag = body[k:k + 4]
                    inner_len = struct.unpack(">I", body[k + 4:k + 8])[0]
                    fields[inner_tag] = body[k + 8:k + inner_len]
                    k += inner_len
                offset = struct.unpack(">I", fields[b"of32"])[0]
                length_field = struct.unpack(">I", fields[b"sz32"])[0]
                files.append((fields[b"fnam"].rstrip(b"\0").decode(),
                              bundle[offset:offset + length_field]))
                j += size
            if not files or not files[0][0].endswith(".amxd"):
                raise ValueError(f"no .amxd inside the container: {files}")
            payload = files[0][1].rstrip(b"\0")
            json.loads(payload)
            return (f"{kind.decode()} device, chunks {tags}, "
                    f"file {files[0][0]}, {len(payload)} bytes of patcher JSON")
        i += 8 + length
    raise AssertionError("no ptch chunk")


def main() -> int:
    for name, build in ((NAME, patcher), (EVERYTHING, everything_patcher)):
        text = json.dumps(build(), indent="\t", ensure_ascii=False).encode("utf-8")
        (HERE / f"{name}.maxpat").write_bytes(text)
        blob = device(text, name)
        (HERE / f"{name}.amxd").write_bytes(blob)
        print(f"wrote {name}.maxpat ({len(text)} bytes) and {name}.amxd ({len(blob)} bytes)")
        print("verified:", verify(blob))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
