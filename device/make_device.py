"""Build Humppa.maxpat and Humppa.amxd from one description.

The .amxd container is: 12-byte header ("ampf" + length + device kind), a "meta"
chunk, then a "ptch" chunk holding an mx@c bundle whose first file is the
patcher JSON followed by the bundled Node scripts (band.js/everything.js,
panel.js, cli.js). Outer chunk lengths are little-endian, bundle lengths
big-endian.

Bundling the scripts directly inside the .amxd matches how Max freezes a device:
when Live unpacks the .amxd into its temporary folder, node.script always finds
its entry script and local require() modules beside the patcher — no search-path
hacks and no separate .js files to lose.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "Humppa"
MDAT = bytes.fromhex("df781620")

# Bundled JS scripts per device, embedded inside the .amxd mx@c container so
# Live always unpacks them alongside the patcher.
HUMPPA_SCRIPTS = ("band.js", "panel.js", "cli.js")
EVERYTHING_SCRIPTS = ("everything.js", "panel.js", "cli.js")

SLOTS = [str(i) for i in range(1, 17)]

# Dark Live-friendly styling for umenu controls so dropdowns match Live's device view.
MENU_STYLE = {
    "bgfillcolor_type": "color",
    "bgfillcolor_color": [0.16, 0.16, 0.16, 1.0],
    "bgfillcolor_color1": [0.16, 0.16, 0.16, 1.0],
    "bgfillcolor_color2": [0.16, 0.16, 0.16, 1.0],
    "textcolor": [0.92, 0.92, 0.92, 1.0],
}


def _box(box_id, maxclass, rect, presentation_rect=None, **attrs):
    # Infer accurate default inlets/outlets for Max objects so patchlines never
    # reference an outlet index past numoutlets.
    default_out = 0
    default_types: list[str] = []
    if maxclass == "newobj":
        parts = str(attrs.get("text", "")).split(maxsplit=1)
        head = parts[0] if parts else ""
        if head in ("prepend", "deferlow", "loadmess", "delay"):
            default_out, default_types = 1, [""]
    box = {
        "id": box_id,
        "maxclass": maxclass,
        "numinlets": attrs.pop("numinlets", 1),
        "numoutlets": attrs.pop("numoutlets", default_out),
        "outlettype": attrs.pop("outlettype", default_types),
        "patching_rect": rect,
    }
    if presentation_rect is not None:
        box["presentation"] = 1
        box["presentation_rect"] = presentation_rect
    if maxclass == "umenu":
        for k, v in MENU_STYLE.items():
            attrs.setdefault(k, v)
        if "items" in attrs:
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


def _dependency_cache(scripts: tuple[str, ...]) -> list[dict]:
    """Dependency table matching a frozen Max for Live device."""
    return [
        {"name": name, "bootpath": ".", "type": "TEXT", "implicit": 1}
        for name in scripts
    ]


# What the panel says when the Node engine behind it never loads or exits.
LATE = "set engine did not start: open Edit in Max for the reason"
STOPPED = "set engine stopped: open Edit in Max for the reason"


def engine_watch(boxes: list, lines: list, origin: list) -> None:
    """Watch node.script lifecycle, auto-load on loadend, and report failures."""
    x, y = origin
    boxes.extend([
        _box("obj-engine", "newobj", [x + 250.0, y, 160.0, 18.0],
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
        # When node.script finishes loading, immediately trigger load so Live's
        # track menus populate without waiting on a fallback timer.
        _line("obj-engine", "obj-pre-load", outlet=0),
        _line("obj-engine", "obj-engine-bang", outlet=1),
        _line("obj-engine-bang", "obj-engine-stopped"),
        _line("obj-engine-stopped", "obj-status"),
        _line("obj-engine", "obj-print", outlet=2),
    ])


STEPS = (
    "1. put a MIDI clip with your line on a track",
    "2. refresh fills source and target track menus",
    "3. pick role, feel, explore and target slot",
    "4. WRITE: new clips land in the set, yours stays",
)
EVERYTHING_STEPS = (
    "1. pick a tool: only the menus it uses are shown",
    "2. refresh fills source and target track menus",
    "3. adjust the menus (no typing needed)",
    "4. WRITE runs it, and the log says what came back",
)


def steps_and_log(boxes: list, lines: list, steps: tuple[str, ...],
                  steps_at: tuple[float, float], log_rect: tuple[float, float, float],
                  waiting: str, steps_width: float = 250.0) -> None:
    """The quick start, always in view, and three lines of log, newest on top."""
    x, y = steps_at
    for index, text in enumerate(steps):
        boxes.append(_box(f"obj-step-{index + 1}", "comment",
                          [700.0, 10.0 + index * 18.0, 280.0, 16.0],
                          [x, y + index * 12.0, steps_width, 12.0],
                          text=text, fontsize=9.0))
    x, y, width = log_rect
    for index, suffix in enumerate(("", "-2", "-3")):
        boxes.append(_box(f"obj-status{suffix}", "comment",
                          [700.0, 100.0 + index * 18.0, 400.0, 16.0],
                          [x, y + index * 15.0, width, 15.0],
                          text="" if suffix else waiting, fontsize=10.0))
        boxes.append(_box(f"obj-set{suffix}", "newobj",
                          [1110.0, 100.0 + index * 18.0, 70.0, 18.0],
                          text="prepend set", numoutlets=1, outlettype=[""]))
        lines.append(_line("obj-route-out", f"obj-set{suffix}", outlet=index))
        lines.append(_line(f"obj-set{suffix}", f"obj-status{suffix}"))


def launch_switch(boxes: list, lines: list, at: tuple[float, float], size: float,
                  label_width: float = 48.0) -> None:
    """Play what a press writes as soon as it is written. Off until asked for."""
    x, y = at
    boxes.extend([
        _box("obj-launch", "live.toggle", [700.0, 220.0, 20.0, 20.0], [x, y, size, size],
             parameter_enable=0, numoutlets=1, outlettype=[""], varname="obj-launch"),
        _box("obj-launch-label", "comment", [724.0, 220.0, 60.0, 16.0],
             [x + size + 4.0, y + (size - 16.0) / 2, label_width, 16.0], text="launch",
             varname="obj-launch-label"),
        _box("obj-pre-launch", "newobj", [790.0, 220.0, 100.0, 18.0],
             text="prepend launch", numoutlets=1, outlettype=[""]),
    ])
    lines.append(_line("obj-launch", "obj-pre-launch"))
    lines.append(_line("obj-pre-launch", "obj-node"))


def patcher() -> dict:
    # Compact, menu-driven Live panel: zero textedit boxes.
    boxes = [
        _box("obj-title", "comment", [10.0, 10.0, 200.0, 18.0], [8.0, 4.0, 180.0, 18.0],
             text="HUMPPA", fontsize=13.0),
        # Left column: source, role, instrument, style, feel, explore
        _box("obj-src-label", "comment", [10.0, 28.0, 90.0, 16.0], [8.0, 26.0, 74.0, 16.0],
             text="source track"),
        _box("obj-src", "umenu", [100.0, 26.0, 160.0, 20.0], [86.0, 24.0, 196.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["1"]),
        _box("obj-role-label", "comment", [10.0, 50.0, 60.0, 16.0], [8.0, 49.0, 74.0, 16.0],
             text="role"),
        _box("obj-role", "umenu", [100.0, 48.0, 160.0, 20.0], [86.0, 47.0, 196.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["band", "bass", "rhythm", "harmony", "melody", "drums"]),
        _box("obj-inst-label", "comment", [10.0, 72.0, 60.0, 16.0], [8.0, 72.0, 74.0, 16.0],
             text="instrument"),
        _box("obj-inst", "umenu", [100.0, 70.0, 160.0, 20.0], [86.0, 70.0, 196.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["auto", "electric-guitar", "acoustic-guitar", "electric-bass",
                    "drum-kit", "percussion", "piano", "electric-piano",
                    "organ", "strings", "brass"]),
        _box("obj-style-label", "comment", [10.0, 94.0, 60.0, 16.0], [8.0, 95.0, 74.0, 16.0],
             text="style"),
        _box("obj-style", "umenu", [100.0, 92.0, 160.0, 20.0], [86.0, 93.0, 196.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["auto", "heavy", "sparse", "stabs", "strummed", "picked",
                    "driving", "walking", "rock", "halftime", "busy", "shaker",
                    "tambourine", "comp", "broken", "pad", "swell", "line",
                    "queen", "offbeat", "stab"]),
        _box("obj-feel-label", "comment", [440.0, 116.0, 40.0, 16.0],
             [8.0, 118.0, 74.0, 16.0], text="feel"),
        _box("obj-feel", "umenu", [486.0, 114.0, 160.0, 20.0],
             [86.0, 116.0, 196.0, 20.0], parameter_enable=0, numoutlets=3,
             outlettype=["int", "", ""], items=["flat", "sections"]),
        _box("obj-explore-label", "comment", [440.0, 140.0, 46.0, 16.0],
             [8.0, 141.0, 74.0, 16.0], text="explore"),
        _box("obj-explore", "umenu", [486.0, 138.0, 160.0, 20.0],
             [86.0, 139.0, 196.0, 20.0], parameter_enable=0, numoutlets=3,
             outlettype=["int", "", ""], items=["off", "mild", "adventurous", "wild"]),
        # Middle column: target track menu, first slot menu, actions
        _box("obj-tgt-label", "comment", [10.0, 144.0, 72.0, 16.0], [296.0, 26.0, 76.0, 16.0],
             text="target track"),
        _box("obj-tgt", "umenu", [100.0, 142.0, 160.0, 20.0], [376.0, 24.0, 152.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=["1", "2 (new track)"]),
        _box("obj-slot-label", "comment", [170.0, 144.0, 72.0, 16.0], [296.0, 50.0, 76.0, 16.0],
             text="first slot"),
        _box("obj-slot", "umenu", [210.0, 142.0, 80.0, 20.0], [376.0, 48.0, 68.0, 20.0],
             parameter_enable=0, numoutlets=3, outlettype=["int", "", ""],
             items=SLOTS),
        _box("obj-write", "live.button", [10.0, 176.0, 60.0, 20.0], [296.0, 76.0, 24.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-write-label", "comment", [80.0, 176.0, 80.0, 16.0], [324.0, 80.0, 54.0, 16.0],
             text="WRITE", fontsize=12.0),
        _box("obj-refresh", "live.button", [170.0, 176.0, 30.0, 20.0], [386.0, 76.0, 24.0, 24.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-refresh-label", "comment", [205.0, 176.0, 60.0, 16.0],
             [414.0, 80.0, 52.0, 16.0], text="refresh"),
        # Patching infrastructure (hidden in presentation)
        _box("obj-pre-src", "newobj", [10.0, 206.0, 90.0, 18.0], text="prepend source"),
        _box("obj-pre-role", "newobj", [110.0, 206.0, 90.0, 18.0], text="prepend role"),
        _box("obj-pre-inst", "newobj", [210.0, 206.0, 90.0, 18.0], text="prepend instrument"),
        _box("obj-pre-tgt", "newobj", [310.0, 206.0, 90.0, 18.0], text="prepend target"),
        _box("obj-pre-slot", "newobj", [410.0, 206.0, 90.0, 18.0], text="prepend slot"),
        _box("obj-pre-write", "newobj", [10.0, 236.0, 90.0, 18.0], text="prepend write"),
        _box("obj-pre-refresh", "newobj", [110.0, 236.0, 90.0, 18.0], text="prepend refresh"),
        _box("obj-pre-load", "newobj", [210.0, 236.0, 90.0, 18.0], text="prepend load"),
        _box("obj-pre-style", "newobj", [10.0, 296.0, 90.0, 18.0], text="prepend style"),
        _box("obj-pre-feel", "newobj", [656.0, 114.0, 90.0, 18.0], text="prepend feel"),
        _box("obj-pre-explore", "newobj", [656.0, 138.0, 90.0, 18.0], text="prepend explore"),
        _box("obj-init-tgt", "newobj", [100.0, 124.0, 70.0, 18.0], text="loadmess 1"),
        _box("obj-set-tgt", "newobj", [176.0, 124.0, 70.0, 18.0], text="prepend set"),
        _box("obj-route-out", "newobj", [310.0, 250.0, 180.0, 18.0],
             text="route status status-2 status-3 tracks target-tracks",
             numoutlets=6, outlettype=[""] * 6),
        _box("obj-this", "newobj", [10.0, 266.0, 90.0, 18.0],
             text="live.thisdevice", numoutlets=3, outlettype=["bang", "", ""]),
        _box("obj-defer", "newobj", [10.0, 290.0, 60.0, 18.0], text="deferlow"),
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
        _line("obj-tgt", "obj-pre-tgt", outlet=1),
        _line("obj-slot", "obj-pre-slot", outlet=1),
        _line("obj-role", "obj-pre-role"),
        _line("obj-inst", "obj-pre-inst"),
        _line("obj-style", "obj-pre-style"),
        _line("obj-feel", "obj-pre-feel"),
        _line("obj-explore", "obj-pre-explore"),
        _line("obj-write", "obj-pre-write"),
        _line("obj-refresh", "obj-pre-refresh"),
        _line("obj-this", "obj-pre-load"),
        _line("obj-this", "obj-defer"),
        _line("obj-defer", "obj-start"),
        _line("obj-start", "obj-node"),
        _line("obj-pre-src", "obj-node"),
        _line("obj-pre-role", "obj-node"),
        _line("obj-pre-inst", "obj-node"),
        _line("obj-pre-style", "obj-node"),
        _line("obj-pre-feel", "obj-node"),
        _line("obj-pre-explore", "obj-node"),
        _line("obj-pre-tgt", "obj-node"),
        _line("obj-pre-slot", "obj-node"),
        _line("obj-pre-write", "obj-node"),
        _line("obj-pre-refresh", "obj-node"),
        _line("obj-pre-load", "obj-node"),
        _line("obj-midiin", "obj-midiout"),
        _line("obj-init-tgt", "obj-set-tgt"),
        _line("obj-set-tgt", "obj-tgt"),
        _line("obj-node", "obj-route-out", outlet=0),
        _line("obj-route-out", "obj-src", outlet=3),
        _line("obj-route-out", "obj-tgt", outlet=4),
    ]
    steps_and_log(boxes, lines, STEPS, (552.0, 24.0), (296.0, 110.0, 490.0),
                  "waiting for Live", steps_width=234.0)
    launch_switch(boxes, lines, (474.0, 78.0), 20.0, label_width=48.0)
    engine_watch(boxes, lines, [10.0, 320.0])
    return {"patcher": {
        "fileversion": 1,
        "appversion": {"major": 8, "minor": 6, "revision": 5,
                       "architecture": "x64", "modernui": 1},
        "classnamespace": "box",
        "rect": [40.0, 40.0, 640.0, 420.0],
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
        "devicewidth": 794.0,
        "deviceheight": 168.0,
        "description": "Reads MIDI tracks in the set and writes a new part back. Rules only.",
        "digest": "",
        "tags": "",
        "style": "",
        "boxes": boxes,
        "lines": lines,
        "dependency_cache": _dependency_cache(HUMPPA_SCRIPTS),
    }}


# ---------------------------------------------------------------- everything
#
# The second device is the same trick over three engines: humppa arranges, the
# ableton tools generate chords and drums, imagine-music generates material.
# Nothing of theirs is in here; the panel runs their own commands, and every
# control is a menu or toggle (zero textedit boxes).

EVERYTHING = "HumppaEverything"

TOOLS = ["humppa: band", "humppa: strings", "humppa: organ",
         "ableton: chords", "ableton: drums", "ableton: harmonize",
         "ableton: reharmonize", "imagine: generate"]

KEYS = ["auto", "C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
SCALES = ["auto", "major", "minor", "dorian", "phrygian", "lydian",
          "mixolydian", "locrian", "harmonic_minor", "melodic_minor",
          "pentatonic_major", "pentatonic_minor", "blues"]
PROGRESSIONS = ["auto", "I IV V vi", "I V vi IV", "ii V I", "I vi IV V",
                "i VI III VII", "i iv v i", "I IV I V", "vi IV I V",
                "i VII VI V"]
TIME_SIGNATURES = ["auto", "4/4", "3/4", "6/8", "5/4", "7/8", "2/4", "12/8"]
DRUM_STYLES = ["auto", "rock", "pop", "jazz", "funk", "hip_hop", "house",
               "techno", "dnb", "metal", "prog_metal_7_8", "ballad",
               "waltz", "shuffle"]
CLIPS_PRESETS = ["auto", "1:1,2:1", "1:1,2:2", "1:1,3:1", "2:1,3:1"]

# Every control on the panel is an integrated dropdown menu.
# Tuple: (name, kind, items, outlet) — outlet 1 sends item text, outlet 0 index.
FIELDS = [
    ("tool", "menu", TOOLS, 0),
    ("source", "menu", ["1"], 1),
    ("target", "menu", ["1", "2 (new track)"], 1),
    ("slot", "menu", SLOTS, 1),
    ("key", "menu", KEYS, 0),
    ("scale", "menu", SCALES, 0),
    ("progression", "menu", PROGRESSIONS, 0),
    ("clips", "menu", CLIPS_PRESETS, 0),
    ("time-signature", "menu", TIME_SIGNATURES, 0),
    ("style", "menu", DRUM_STYLES, 0),
]

# Where each menu sits: column, row. Menus that share a place belong to
# different tools, and everything.js shows one tool's at a time.
PLACES = {
    "tool": (0, 0), "source": (0, 1), "target": (0, 2), "slot": (0, 3),
    "key": (1, 0), "scale": (1, 1), "progression": (1, 2),
    "time-signature": (1, 0), "style": (1, 1), "clips": (1, 0),
}
# What the first tool in the menu uses, so the file opens on that view before
# the engine is there to ask for one.
FIRST_VIEW = {"tool", "source", "target", "slot"}
ENGINES = ("humppa", "ableton", "imagine")


def _named(name: str, shown: bool) -> dict:
    """What a box needs for the patcher to show and hide it."""
    return {"varname": name} if shown else {"varname": name, "hidden": 1}


def everything_patcher() -> dict:
    boxes = [
        _box("obj-title", "comment", [10.0, 8.0, 220.0, 18.0], [8.0, 4.0, 260.0, 18.0],
             text="HUMPPA EVERYTHING", fontsize=13.0),
        _box("obj-slot-first-label", "comment", [10.0, 480.0, 90.0, 16.0],
             [8.0, 92.0, 88.0, 16.0], text="first slot to try",
             **_named("obj-slot-first-label", True)),
    ]
    boxes.extend(_box(f"obj-group-{engine}", "comment", [700.0, 200.0, 200.0, 16.0],
                      [536.0, 4.0, 250.0, 16.0], text=f"{engine} engine",
                      **_named(f"obj-group-{engine}", engine == ENGINES[0]))
                 for engine in ENGINES)
    lines = []
    for index, (name, _kind, items, outlet) in enumerate(FIELDS):
        y = 32.0 + index * 24.0
        col, row = PLACES[name]
        shown = name in FIRST_VIEW
        named = _named(f"obj-{name}", shown)
        px = 8.0 + col * 264.0
        py = 26.0 + row * 22.0
        boxes.append(_box(f"obj-{name}-label", "comment", [10.0, y, 90.0, 16.0],
                          [px, py, 88.0, 16.0], text=name,
                          **_named(f"obj-{name}-label", shown and name != "slot")))
        rect = [104.0, y, 200.0, 20.0]
        width = 72.0 if name == "slot" else 164.0
        present = [px + 90.0, py - 2.0, width, 19.0]
        boxes.append(_box(f"obj-{name}", "umenu", rect, present,
                          parameter_enable=0, numoutlets=3,
                          outlettype=["int", "", ""], items=list(items), **named))
        boxes.append(_box(f"obj-pre-{name}", "newobj", [330.0, y, 110.0, 18.0],
                          text=f"prepend {name}"))
        lines.append(_line(f"obj-{name}", f"obj-pre-{name}", outlet=outlet))
        lines.append(_line(f"obj-pre-{name}", "obj-node"))

    y = 32.0 + len(FIELDS) * 24.0
    boxes.extend([
        _box("obj-write", "live.button", [10.0, y, 60.0, 20.0], [8.0, 120.0, 22.0, 22.0],
             parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-write-label", "comment", [80.0, y, 80.0, 16.0], [34.0, 123.0, 48.0, 16.0],
             text="WRITE", fontsize=12.0),
        _box("obj-refresh", "live.button", [170.0, y, 30.0, 20.0],
             [90.0, 120.0, 22.0, 22.0], parameter_enable=0, numoutlets=1, outlettype=[""]),
        _box("obj-refresh-label", "comment", [205.0, y, 60.0, 16.0],
             [116.0, 123.0, 48.0, 16.0], text="refresh"),
        _box("obj-pre-write", "newobj", [330.0, y, 90.0, 18.0], text="prepend write"),
        _box("obj-pre-refresh", "newobj", [330.0, y + 24.0, 90.0, 18.0],
             text="prepend refresh"),
        _box("obj-pre-load", "newobj", [430.0, y + 24.0, 90.0, 18.0], text="prepend load"),
        _box("obj-init-tgt", "newobj", [104.0, y + 60.0, 70.0, 18.0], text="loadmess 1"),
        _box("obj-set-tgt", "newobj", [180.0, y + 60.0, 70.0, 18.0], text="prepend set"),
        _box("obj-route-out", "newobj", [430.0, y + 24.0, 210.0, 18.0],
             text="route status status-2 status-3 tracks target-tracks panel",
             numoutlets=7, outlettype=[""] * 7),
        # shows and hides the menus by name, when the tool changes
        _box("obj-patcher", "newobj", [700.0, y + 24.0, 80.0, 18.0],
             text="thispatcher", numoutlets=2, outlettype=["", ""]),
        _box("obj-this", "newobj", [10.0, y + 60.0, 90.0, 18.0],
             text="live.thisdevice", numoutlets=3, outlettype=["bang", "", ""]),
        _box("obj-defer", "newobj", [10.0, y + 84.0, 60.0, 18.0], text="deferlow"),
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
        _line("obj-route-out", "obj-source", outlet=3),
        _line("obj-route-out", "obj-target", outlet=4),
        _line("obj-route-out", "obj-patcher", outlet=5),
    ])
    steps_and_log(boxes, lines, EVERYTHING_STEPS, (536.0, 24.0), (174.0, 114.0, 612.0),
                  "ready", steps_width=250.0)
    launch_switch(boxes, lines, (8.0, 146.0), 18.0, label_width=54.0)
    engine_watch(boxes, lines, [10.0, y + 110.0])
    return {"patcher": {
        "fileversion": 1,
        "appversion": {"major": 8, "minor": 6, "revision": 5,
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
        "devicewidth": 794.0,
        "deviceheight": 168.0,
        "description": "One panel over humppa, the ableton tools and imagine-music.",
        "digest": "",
        "tags": "",
        "style": "",
        "boxes": boxes,
        "lines": lines,
        "dependency_cache": _dependency_cache(EVERYTHING_SCRIPTS),
    }}


def _outer(tag: bytes, payload: bytes) -> bytes:
    return tag + struct.pack("<I", len(payload)) + payload


def _inner(tag: bytes, payload: bytes) -> bytes:
    return tag + struct.pack(">I", 8 + len(payload)) + payload


def _padded(name: str) -> bytes:
    raw = name.encode("utf-8")
    return raw + b"\0" * (4 - len(raw) % 4)


def _dire(name: str, ftype: bytes, offset: int, size: int, flag: int) -> bytes:
    return _inner(b"dire", b"".join([
        _inner(b"type", ftype),
        _inner(b"fnam", _padded(name)),
        _inner(b"sz32", struct.pack(">I", size)),
        _inner(b"of32", struct.pack(">I", offset)),
        _inner(b"vers", struct.pack(">I", 0)),
        _inner(b"flag", struct.pack(">I", flag)),
        _inner(b"mdat", MDAT),
    ]))


def device(patcher_bytes: bytes, name: str = NAME,
           extras: tuple[tuple[str, bytes], ...] = ()) -> bytes:
    """Pack patcher JSON and bundled JS files into a frozen .amxd container."""
    main_data = patcher_bytes.rstrip(b"\0") + b"\0"
    entries: list[tuple[str, bytes, bytes, int]] = [
        (name + ".amxd", b"JSON", main_data, 17),
    ]
    for filename, content in extras:
        entries.append((filename, b"TEXT", content, 0))

    payloads = bytearray()
    dires = bytearray()
    offset = 16
    for filename, ftype, content, flag in entries:
        dires.extend(_dire(filename, ftype, offset, len(content), flag))
        payloads.extend(content)
        offset += len(content)

    bundle = (b"mx@c" + struct.pack(">III", 16, 0, offset)
              + bytes(payloads) + _inner(b"dlst", bytes(dires)))
    head = _outer(b"ampf", b"mmmm") + _outer(b"meta", struct.pack("<I", 7))
    return head + _outer(b"ptch", bundle)


def bundled_files(blob: bytes) -> dict[str, bytes]:
    """Read every file stored inside an .amxd mx@c container."""
    if blob[:4] != b"ampf":
        raise ValueError("no ampf magic")
    i = 12
    while i < len(blob):
        tag = blob[i:i + 4]
        length = struct.unpack("<I", blob[i + 4:i + 8])[0]
        if tag == b"ptch":
            bundle = blob[i + 8:i + 8 + length]
            if bundle[:4] != b"mx@c":
                raise ValueError("no mx@c bundle")
            _, _, directory = struct.unpack(">III", bundle[4:16])
            listing = bundle[directory:]
            if listing[:4] != b"dlst":
                raise ValueError("no dlst directory")
            end = struct.unpack(">I", listing[4:8])[0]
            j, files = 8, {}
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
                fname = fields[b"fnam"].rstrip(b"\0").decode()
                files[fname] = bundle[offset:offset + length_field]
                j += size
            return files
        i += 8 + length
    raise AssertionError("no ptch chunk")


def verify(blob: bytes) -> str:
    """Walk the container the way a reader would, and check every bundled file."""
    if blob[:4] != b"ampf":
        raise ValueError("no ampf magic")
    kind = blob[8:12]
    i, tags = 12, []
    while i < len(blob):
        tag = blob[i:i + 4]
        length = struct.unpack("<I", blob[i + 4:i + 8])[0]
        tags.append(tag.decode("latin-1"))
        i += 8 + length
    files = bundled_files(blob)
    main = next((fname for fname in files if fname.endswith(".amxd")), None)
    if main is None:
        raise ValueError(f"no .amxd inside the container: {list(files)}")
    payload = files[main].rstrip(b"\0")
    json.loads(payload)
    extras = [fname for fname in files if fname != main]
    extra_note = f", bundled {extras}" if extras else ""
    return (f"{kind.decode()} device, chunks {tags}, "
            f"file {main}, {len(payload)} bytes of patcher JSON{extra_note}")


def main() -> int:
    builds = (
        (NAME, patcher, HUMPPA_SCRIPTS),
        (EVERYTHING, everything_patcher, EVERYTHING_SCRIPTS),
    )
    for name, build, scripts in builds:
        text = json.dumps(build(), indent="\t", ensure_ascii=False).encode("utf-8")
        (HERE / f"{name}.maxpat").write_bytes(text)
        extras = tuple((fname, (HERE / fname).read_bytes()) for fname in scripts)
        blob = device(text, name, extras=extras)
        (HERE / f"{name}.amxd").write_bytes(blob)
        print(f"wrote {name}.maxpat ({len(text)} bytes) and {name}.amxd ({len(blob)} bytes)")
        print("verified:", verify(blob))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
