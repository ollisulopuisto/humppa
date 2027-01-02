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
    if maxclass == "umenu" and "items" in attrs:
        raw = list(attrs["items"])
        comma_items = []
        for idx, item in enumerate(raw):
            if idx:
                comma_items.append(",")
            comma_items.append(item)
        attrs["items"] = comma_items
    box.update(attrs)
    return {"box": box}


def _line(source, destination, outlet=0, inlet=0):
    return {"patchline": {"source": [source, outlet], "destination": [destination, inlet]}}


# Where the device's scripts live once it is installed, and what the panel says
# when the engine behind them is not running.
#
# Live does not run a Max for Live device from the folder it was installed in:
# Max works from its own copy of the patch, so a bare `node.script band.js` can
# resolve to nothing and the Node process never loads. Opening the device with
# Edit in Max hides the fault, because then the patch is the file in the User
# Library and that folder is searched. Naming the install folder as a search
# path makes the script findable either way, and the panel's own clock notices
# when nothing ever started, so a dead engine says so in the device instead of
# leaving the status line on "waiting for Live" for ever.
INSTALL_FOLDER = "~/Music/Ableton/User Library"
# the unzipped or linked package, where device and script are dragged from as they are
SCRIPT_FOLDERS = (INSTALL_FOLDER, f"{INSTALL_FOLDER}/humppa/device")
LATE = "set engine did not start: open Edit in Max for the reason"
STOPPED = "set engine stopped: open Edit in Max for the reason"


def engine_watch(boxes: list, lines: list, origin: list) -> None:
    """Add the search path, the clock and the engine's own report to a panel."""
    x, y = origin
    boxes.extend([
        *(_box(f"obj-declare-{index}", "newobj", [x, y - 24.0 * index, 240.0, 18.0],
               text=f'declare path "{folder}"')
          for index, folder in enumerate(SCRIPT_FOLDERS)),
        _box("obj-engine", "newobj", [x + 250.0, y, 150.0, 18.0],
             text="route loadend terminated", numoutlets=3, outlettype=["", "", ""]),
        _box("obj-engine-ok", "newobj", [x + 250.0, y + 24.0, 80.0, 18.0],
             text="prepend stop", numoutlets=1, outlettype=[""]),
        _box("obj-engine-bang", "newobj", [x + 340.0, y + 24.0, 40.0, 18.0],
             text="t b", numoutlets=1, outlettype=["bang"]),
        _box("obj-engine-stopped", "message", [x + 390.0, y + 24.0, 220.0, 18.0],
             text=STOPPED, numoutlets=1, outlettype=[""]),
        _box("obj-wait", "newobj", [x, y + 24.0, 90.0, 18.0],
             text="delay 8000", numoutlets=1, outlettype=["bang"]),
        _box("obj-late", "message", [x, y + 48.0, 220.0, 18.0],
             text=LATE, numoutlets=1, outlettype=[""]),
    ])
    lines.extend([
        _line("obj-this", "obj-wait"),
        _line("obj-wait", "obj-late"),
        _line("obj-late", "obj-status"),
        _line("obj-node", "obj-engine", outlet=1),
        _line("obj-engine", "obj-engine-ok", outlet=0),
        _line("obj-engine-ok", "obj-wait"),
        _line("obj-engine", "obj-engine-bang", outlet=1),
        _line("obj-engine-bang", "obj-engine-stopped"),
        _line("obj-engine-stopped", "obj-status"),
        _line("obj-engine", "obj-print", outlet=2),
    ])


STEPS = (
    "1. put a MIDI clip with your line on a track",
    "2. refresh, then pick that track as the source",
    "3. choose what to add, and the track it goes on",
    "4. WRITE: new clips land in the set, yours stays",
)
EVERYTHING_STEPS = (
    "1. pick a tool: only the fields it uses are shown",
    "2. set the engine's folder above, once",
    "3. refresh names the target track from the set",
    "4. WRITE runs it, and the log says what came back",
)


def steps_and_log(boxes: list, lines: list, steps: tuple[str, ...],
                  steps_at: tuple[float, float], log_rect: tuple[float, float, float],
                  waiting: str) -> None:
    """The quick start, always in view, and three lines of log, newest on top."""
    x, y = steps_at
    for index, text in enumerate(steps):
        boxes.append(_box(f"obj-step-{index + 1}", "comment",
                          [700.0, 10.0 + index * 18.0, 280.0, 16.0],
                          [x, y + index * 12.0, 262.0, 12.0], text=text, fontsize=9.0))
    x, y, width = log_rect
    for index, suffix in enumerate(("", "-2", "-3")):
        boxes.append(_box(f"obj-status{suffix}", "comment",
                          [700.0, 100.0 + index * 18.0, 400.0, 16.0],
                          [x, y + index * 15.0, width, 15.0],
                          text="" if suffix else waiting, fontsize=10.0))
        boxes.append(_box(f"obj-set{suffix}", "newobj",
                          [1110.0, 100.0 + index * 18.0, 70.0, 18.0], text="prepend set"))
        lines.append(_line("obj-route-out", f"obj-set{suffix}", outlet=index))
        lines.append(_line(f"obj-set{suffix}", f"obj-status{suffix}"))


def launch_switch(boxes: list, lines: list, at: tuple[float, float], size: float) -> None:
    """Play what a press writes as soon as it is written. Off until asked for."""
    x, y = at
    boxes.extend([
        _box("obj-launch", "toggle", [700.0, 220.0, 20.0, 20.0], [x, y, size, size],
             parameter_enable=0, numoutlets=1, outlettype=["int"], varname="obj-launch"),
        _box("obj-launch-label", "comment", [724.0, 220.0, 60.0, 16.0],
             [x + size + 4.0, y + (size - 16.0) / 2, 54.0, 16.0], text="launch",
             varname="obj-launch-label"),
        _box("obj-pre-launch", "newobj", [790.0, 220.0, 100.0, 18.0], text="prepend launch"),
    ])
    lines.append(_line("obj-launch", "obj-pre-launch"))
    lines.append(_line("obj-pre-launch", "obj-node"))


def target_name(boxes: list, lines: list, outlet: int, rect: list) -> None:
    """What the set calls the track the target number points at."""
    boxes.append(_box("obj-target-name", "comment", [700.0, 170.0, 200.0, 16.0], rect,
                      text="", varname="obj-target-name"))
    boxes.append(_box("obj-set-target-name", "newobj", [1110.0, 170.0, 70.0, 18.0],
                      text="prepend set"))
    lines.append(_line("obj-route-out", "obj-set-target-name", outlet=outlet))
    lines.append(_line("obj-set-target-name", "obj-target-name"))


def patcher() -> dict:
    boxes = [
        _box("obj-title", "comment", [10.0, 10.0, 200.0, 18.0], [8.0, 6.0, 180.0, 18.0],
             text="HUMPPA", fontsize=13.0),
        _box("obj-src-label", "comment", [10.0, 28.0, 90.0, 16.0], [8.0, 20.0, 74.0, 16.0],
             text="source track"),
        _box("obj-src", "umenu", [100.0, 26.0, 160.0, 20.0], [86.0, 18.0, 200.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["1"]),
        _box("obj-role-label", "comment", [10.0, 50.0, 60.0, 16.0], [8.0, 42.0, 74.0, 16.0],
             text="role"),
        _box("obj-role", "umenu", [100.0, 48.0, 160.0, 20.0], [86.0, 40.0, 200.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["band", "bass", "rhythm", "harmony", "melody", "drums"]),
        _box("obj-inst-label", "comment", [10.0, 72.0, 60.0, 16.0], [8.0, 64.0, 74.0, 16.0],
             text="instrument"),
        _box("obj-inst", "umenu", [100.0, 70.0, 160.0, 20.0], [86.0, 62.0, 200.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["auto", "electric-guitar", "acoustic-guitar", "electric-bass",
                    "drum-kit", "percussion", "piano", "electric-piano",
                    "organ", "strings", "brass"]),
        _box("obj-style-label", "comment", [10.0, 94.0, 60.0, 16.0], [8.0, 86.0, 74.0, 16.0],
             text="style"),
        _box("obj-style", "umenu", [100.0, 92.0, 160.0, 20.0], [86.0, 84.0, 200.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["auto", "heavy", "sparse", "stabs", "strummed", "picked",
                    "driving", "walking", "rock", "halftime", "busy", "shaker",
                    "tambourine", "comp", "broken", "pad", "swell", "line",
                    "queen"]),
        _box("obj-tgt-label", "comment", [10.0, 144.0, 60.0, 16.0], [302.0, 30.0, 72.0, 16.0],
             text="target track"),
        _box("obj-tgt", "number", [100.0, 142.0, 60.0, 18.0], [396.0, 28.0, 52.0, 20.0],
             parameter_enable=0, numoutlets=2, outlettype=["", "bang"],
             minimum=1, maximum=99),
        _box("obj-slot-label", "comment", [170.0, 144.0, 40.0, 16.0], [302.0, 58.0, 90.0, 16.0],
             text="first slot to try"),
        _box("obj-slot", "number", [210.0, 142.0, 50.0, 18.0], [396.0, 56.0, 52.0, 20.0],
             parameter_enable=0, numoutlets=2, outlettype=["", "bang"],
             minimum=1, maximum=16),
        _box("obj-write", "live.button", [10.0, 176.0, 60.0, 20.0], [644.0, 56.0, 24.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-write-label", "comment", [80.0, 176.0, 80.0, 16.0], [672.0, 60.0, 60.0, 16.0],
             text="WRITE", fontsize=12.0),
        _box("obj-refresh", "live.button", [170.0, 176.0, 30.0, 20.0], [740.0, 56.0, 24.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-refresh-label", "comment", [205.0, 176.0, 60.0, 16.0],
             [768.0, 60.0, 52.0, 16.0], text="refresh"),
        _box("obj-folder-label", "comment", [10.0, 226.0, 40.0, 16.0], [302.0, 86.0, 44.0, 16.0],
             text="folder"),
        _box("obj-folder", "textedit", [60.0, 224.0, 260.0, 18.0],
             [350.0, 84.0, 278.0, 20.0], lines=1, keymode=1, outputmode=1,
             numoutlets=4, outlettype=["", "int", "", ""],
             text="~/Music/Ableton/User Library/humppa"),
        _box("obj-route-folder", "newobj", [310.0, 280.0, 70.0, 18.0], text="route text"),
        _box("obj-python-label", "comment", [10.0, 246.0, 40.0, 16.0], [644.0, 86.0, 44.0, 16.0],
             text="python"),
        _box("obj-python", "textedit", [60.0, 244.0, 120.0, 18.0],
             [692.0, 84.0, 214.0, 20.0], lines=1, keymode=1, outputmode=1,
             numoutlets=4, outlettype=["", "int", "", ""],
             text="python3"),
        _box("obj-route-python", "newobj", [410.0, 280.0, 70.0, 18.0], text="route text"),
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
        _box("obj-feel-label", "comment", [440.0, 116.0, 40.0, 16.0],
             [8.0, 110.0, 74.0, 16.0], text="feel"),
        _box("obj-feel", "umenu", [486.0, 114.0, 160.0, 20.0],
             [86.0, 108.0, 200.0, 20.0], parameter_enable=0, numoutlets=3,
             outlettype=["int", "", ""], items=["flat", "sections"]),
        _box("obj-pre-feel", "newobj", [656.0, 114.0, 90.0, 18.0],
             text="prepend feel"),
        _box("obj-explore-label", "comment", [440.0, 140.0, 46.0, 16.0],
             [8.0, 132.0, 74.0, 16.0], text="explore"),
        _box("obj-explore", "umenu", [486.0, 138.0, 160.0, 20.0],
             [86.0, 130.0, 200.0, 20.0], parameter_enable=0, numoutlets=3,
             outlettype=["int", "", ""], items=["off", "mild", "adventurous", "wild"]),
        _box("obj-pre-explore", "newobj", [656.0, 138.0, 90.0, 18.0],
             text="prepend explore"),
        _box("obj-init-tgt", "newobj", [100.0, 124.0, 70.0, 18.0],
             text="loadmess 2", numoutlets=1, outlettype=[""]),
        _box("obj-set-tgt", "newobj", [176.0, 124.0, 70.0, 18.0],
             text="prepend set", numoutlets=1, outlettype=[""]),
        _box("obj-route-out", "newobj", [310.0, 250.0, 120.0, 18.0],
             text="route status status-2 status-3 tracks target-name",
             numoutlets=6, outlettype=[""] * 6),
        _box("obj-this", "newobj", [10.0, 266.0, 90.0, 18.0],
             text="live.thisdevice", numoutlets=2, outlettype=["bang", "bang"]),
        _box("obj-defer", "newobj", [10.0, 290.0, 60.0, 18.0],
             text="deferlow", numoutlets=1, outlettype=[""]),
        _box("obj-start", "message", [76.0, 290.0, 74.0, 18.0],
             text="script start", numoutlets=1, outlettype=[""]),
        _box("obj-midiin", "newobj", [440.0, 266.0, 50.0, 18.0],
             text="midiin", numinlets=1, numoutlets=1, outlettype=["int"]),
        _box("obj-midiout", "newobj", [500.0, 266.0, 55.0, 18.0],
             text="midiout", numinlets=1, numoutlets=0),
        _box("obj-print", "newobj", [340.0, 266.0, 90.0, 18.0], text="print humppa"),
        _box("obj-node", "newobj", [110.0, 266.0, 220.0, 18.0],
             text="node.script band.js @autostart 1",
             numinlets=1, numoutlets=2, outlettype=["", ""]),
    ]
    lines = [
        _line("obj-src", "obj-pre-src", outlet=1),
        _line("obj-role", "obj-pre-role"),
        _line("obj-inst", "obj-pre-inst"),
        _line("obj-tgt", "obj-pre-tgt"),
        _line("obj-slot", "obj-pre-slot"),
        _line("obj-write", "obj-pre-write"),
        _line("obj-refresh", "obj-pre-refresh"),
        _line("obj-this", "obj-pre-load"),
        _line("obj-this", "obj-defer"),
        _line("obj-defer", "obj-start"),
        _line("obj-start", "obj-node"),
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
        _line("obj-folder", "obj-route-folder"),
        _line("obj-route-folder", "obj-pre-folder"),
        _line("obj-python", "obj-route-python"),
        _line("obj-route-python", "obj-pre-python"),
        _line("obj-feel", "obj-pre-feel"),
        _line("obj-pre-feel", "obj-node"),
        _line("obj-explore", "obj-pre-explore"),
        _line("obj-pre-explore", "obj-node"),
        _line("obj-pre-folder", "obj-node"),
        _line("obj-pre-python", "obj-node"),
        _line("obj-midiin", "obj-midiout"),
        _line("obj-init-tgt", "obj-set-tgt"),
        _line("obj-set-tgt", "obj-tgt"),
        _line("obj-node", "obj-route-out", outlet=0),
        _line("obj-route-out", "obj-src", outlet=3),
    ]
    steps_and_log(boxes, lines, STEPS, (644.0, 6.0), (302.0, 112.0, 604.0),
                  "waiting for Live")
    launch_switch(boxes, lines, (826.0, 56.0), 24.0)
    target_name(boxes, lines, 4, [452.0, 30.0, 176.0, 16.0])
    engine_watch(boxes, lines, [10.0, 320.0])
    return {"patcher": {
        "fileversion": 1,
        "appversion": {"major": 8, "minor": 6, "revision": 2,
                       "architecture": "x64", "modernui": 1},
        "classnamespace": "box",
        "rect": [40.0, 40.0, 640.0, 400.0],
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
        "devicewidth": 914.0,
        "deviceheight": 168.0,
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


# Where each field sits: column, row. Fields that share a place belong to
# different tools, and everything.js shows one tool's at a time.
PLACES = {
    "tool": (0, 0), "source": (0, 1), "target": (0, 2), "slot": (0, 3),
    "key": (1, 0), "scale": (1, 1), "progression": (1, 2),
    "time-signature": (1, 0), "style": (1, 1), "clips": (1, 0),
    "humppa": (2, 0), "ableton": (2, 0), "imagine": (2, 0),
    "python": (2, 1), "uv": (2, 1),
}
# What the first tool in the menu uses, so the file opens on that view before
# the engine is there to ask for one.
FIRST_VIEW = {"tool", "source", "target", "slot", "humppa", "python"}
FIELD_LABELS = {"humppa": "folder", "ableton": "folder", "imagine": "folder"}
ENGINES = ("humppa", "ableton", "imagine")


def _named(name: str, shown: bool) -> dict:
    """What a box needs for the patcher to show and hide it."""
    return {"varname": name} if shown else {"varname": name, "hidden": 1}


def everything_patcher() -> dict:
    boxes = [
        _box("obj-title", "comment", [10.0, 8.0, 220.0, 18.0], [8.0, 6.0, 260.0, 18.0],
             text="HUMPPA EVERYTHING", fontsize=13.0),
        _box("obj-slot-first-label", "comment", [10.0, 480.0, 90.0, 16.0],
             [8.0, 92.0, 88.0, 16.0], text="first slot to try",
             **_named("obj-slot-first-label", True)),
    ]
    boxes.extend(_box(f"obj-group-{engine}", "comment", [700.0, 200.0, 200.0, 16.0],
                      [588.0, 6.0, 262.0, 16.0], text=f"{engine} engine",
                      **_named(f"obj-group-{engine}", engine == ENGINES[0]))
                 for engine in ENGINES)
    lines = []
    for index, (name, kind, items, value) in enumerate(FIELDS):
        y = 32.0 + index * 24.0
        col, row = PLACES[name]
        shown = name in FIRST_VIEW
        named = _named(f"obj-{name}", shown)
        px = 8.0 + col * 290.0
        py = 26.0 + row * 22.0
        boxes.append(_box(f"obj-{name}-label", "comment", [10.0, y, 90.0, 16.0],
                          [px, py, 88.0, 16.0], text=FIELD_LABELS.get(name, name),
                          **_named(f"obj-{name}-label", shown and name != "slot")))
        rect = [104.0, y, 200.0, 20.0]
        present = [px + 90.0, py - 2.0, 52.0 if kind == "numbox" else 190.0, 19.0]
        if kind == "menu":
            boxes.append(_box(f"obj-{name}", "umenu", rect, present,
                              parameter_enable=0, numoutlets=3,
                              outlettype=["int", "", ""], items=list(items), **named))
        elif kind == "numbox":
            boxes.append(_box(f"obj-{name}", "number", rect, present,
                              parameter_enable=0, numoutlets=2,
                              outlettype=["", "bang"], minimum=1, maximum=99,
                              **named))
        else:
            boxes.append(_box(f"obj-{name}", "textedit", rect, present,
                              lines=1, keymode=1, outputmode=1,
                              numoutlets=4, outlettype=["", "int", "", ""],
                              text=str(value), **named))
            boxes.append(_box(f"obj-route-{name}", "newobj", [260.0, y, 70.0, 18.0],
                              text="route text"))
        boxes.append(_box(f"obj-pre-{name}", "newobj", [330.0, y, 110.0, 18.0],
                          text=f"prepend {name}"))
        if kind == "text":
            lines.append(_line(f"obj-{name}", f"obj-route-{name}"))
            lines.append(_line(f"obj-route-{name}", f"obj-pre-{name}"))
        else:
            lines.append(_line(f"obj-{name}", f"obj-pre-{name}"))
        lines.append(_line(f"obj-pre-{name}", "obj-node"))

    y = 32.0 + len(FIELDS) * 24.0
    boxes.extend([
        _box("obj-write", "live.button", [10.0, y, 60.0, 20.0], [8.0, 126.0, 22.0, 22.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-write-label", "comment", [80.0, y, 80.0, 16.0], [34.0, 129.0, 48.0, 16.0],
             text="WRITE", fontsize=12.0),
        _box("obj-refresh", "live.button", [170.0, y, 30.0, 20.0],
             [90.0, 126.0, 22.0, 22.0], parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-refresh-label", "comment", [205.0, y, 60.0, 16.0],
             [116.0, 129.0, 48.0, 16.0], text="refresh"),
        _box("obj-pre-write", "newobj", [330.0, y, 90.0, 18.0], text="prepend write"),
        _box("obj-pre-refresh", "newobj", [330.0, y + 24.0, 90.0, 18.0],
             text="prepend refresh"),
        _box("obj-pre-load", "newobj", [430.0, y + 24.0, 90.0, 18.0], text="prepend load"),
        _box("obj-init-tgt", "newobj", [104.0, y + 60.0, 70.0, 18.0],
             text="loadmess 2", numoutlets=1, outlettype=[""]),
        _box("obj-set-tgt", "newobj", [180.0, y + 60.0, 70.0, 18.0],
             text="prepend set", numoutlets=1, outlettype=[""]),
        _box("obj-route-out", "newobj", [430.0, y + 24.0, 90.0, 18.0],
             text="route status status-2 status-3 target-name panel",
             numoutlets=6, outlettype=[""] * 6),
        # shows and hides the fields by name, when the tool changes
        _box("obj-patcher", "newobj", [700.0, y + 24.0, 80.0, 18.0],
             text="thispatcher", numoutlets=2, outlettype=["", ""]),
        _box("obj-this", "newobj", [10.0, y + 60.0, 90.0, 18.0],
             text="live.thisdevice", numoutlets=2, outlettype=["bang", "bang"]),
        _box("obj-defer", "newobj", [10.0, y + 84.0, 60.0, 18.0],
             text="deferlow", numoutlets=1, outlettype=[""]),
        _box("obj-start", "message", [76.0, y + 84.0, 74.0, 18.0],
             text="script start", numoutlets=1, outlettype=[""]),
        _box("obj-midiin", "newobj", [660.0, y + 60.0, 50.0, 18.0],
             text="midiin", numinlets=1, numoutlets=1, outlettype=["int"]),
        _box("obj-midiout", "newobj", [720.0, y + 60.0, 55.0, 18.0],
             text="midiout", numinlets=1, numoutlets=0),
        _box("obj-print", "newobj", [560.0, y + 60.0, 90.0, 18.0], text="print humppa"),
        _box("obj-node", "newobj", [330.0, y + 60.0, 220.0, 18.0],
             text="node.script everything.js @autostart 1",
             numinlets=1, numoutlets=2, outlettype=["", ""]),
    ])
    # the wires, in their own list: a patchline in `boxes` is not a connection,
    # it is an entry a reader skips, which is how this panel shipped unconnected
    lines.extend([
        _line("obj-write", "obj-pre-write"),
        _line("obj-refresh", "obj-pre-refresh"),
        _line("obj-this", "obj-pre-load"),
        _line("obj-this", "obj-defer"),
        _line("obj-defer", "obj-start"),
        _line("obj-start", "obj-node"),
        _line("obj-pre-write", "obj-node"),
        _line("obj-pre-refresh", "obj-node"),
        _line("obj-pre-load", "obj-node"),
        _line("obj-midiin", "obj-midiout"),
        _line("obj-init-tgt", "obj-set-tgt"),
        _line("obj-set-tgt", "obj-target"),
        _line("obj-node", "obj-route-out", outlet=0),
        _line("obj-route-out", "obj-patcher", outlet=4),
    ])
    steps_and_log(boxes, lines, EVERYTHING_STEPS, (588.0, 68.0), (180.0, 120.0, 690.0),
                  "ready")
    launch_switch(boxes, lines, (8.0, 150.0), 18.0)
    target_name(boxes, lines, 3, [156.0, 70.0, 132.0, 16.0])
    engine_watch(boxes, lines, [10.0, y + 110.0])
    return {"patcher": {
        "fileversion": 1,
        "appversion": {"major": 8, "minor": 6, "revision": 2,
                       "architecture": "x64", "modernui": 1},
        "classnamespace": "box",
        "rect": [40.0, 40.0, 640.0, 580.0],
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
        "devicewidth": 880.0,
        "deviceheight": 168.0,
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
