"""Drum maps: which MIDI note each drum of the kit is on.

A drum kit has no pitch. The same part played into a GM kit, a Drum Rack with a
sample pack loaded, or a hardware drum machine lands on different notes for the
same drum, so a part written in GM numbers plays the wrong kit the moment the
generator changes.

humppa writes drums as roles, kick and snare and hat and the rest, and the map
decides which note each role is written to. GM is the default and the shipped
map. A map is plain data, so another kit is a file, not code:

    {"name": "my kit", "note": "where it came from", "roles": {"kick": 36, ...}}

A user map lives beside the shipped ones and is chosen by name or by path.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

ROLES = ("kick", "snare", "hat", "open_hat", "ride", "crash",
         "low_tom", "mid_tom", "high_tom", "floor_tom", "clap")

# General MIDI percussion, the map every drum machine and sample pack is
# described against, and the one humppa wrote before there were maps.
GM_ROLES = {
    "kick": 36, "snare": 38, "hat": 42, "open_hat": 46, "ride": 51,
    "crash": 49, "low_tom": 45, "mid_tom": 47, "high_tom": 50,
    "floor_tom": 43, "clap": 39,
}

# What a pad is called in the wild, matched against a role. A Drum Rack loaded
# with a sample pack says "Kick 808", "Snare Tight", "Closed Hat", "OH", and the
# map has to survive that without a list of every pack ever made.
WORDS = {
    "kick": ("kick", "bd", "bassdrum", "bass drum", "kik"),
    "snare": ("snare", "sd", "snr", "rim"),
    "hat": ("hat", "hh", "ch", "closed hat", "closedhat", "hihat", "hi-hat"),
    "open_hat": ("open hat", "openhat", "oh", "open hh", "open"),
    "ride": ("ride", "rd"),
    "crash": ("crash", "cr", "china", "splash"),
    "low_tom": ("low tom", "tom low", "lowtom", "tom 1", "tom1", "lt"),
    "mid_tom": ("mid tom", "tom mid", "midtom", "tom 2", "tom2", "mt"),
    "high_tom": ("high tom", "tom high", "hightom", "tom 3", "tom3", "ht", "tom"),
    "floor_tom": ("floor tom", "tom floor", "floortom", "floor", "ft"),
    "clap": ("clap", "cp", "snap"),
}


@dataclass(frozen=True)
class DrumMap:
    name: str
    roles: dict[str, int] = field(default_factory=lambda: dict(GM_ROLES))
    note: str = ""

    def note_for(self, role: str) -> int:
        return self.roles.get(role, GM_ROLES.get(role, 36))

    def as_json(self) -> dict:
        return {"name": self.name, "note": self.note, "roles": dict(self.roles)}

    def missing(self) -> list[str]:
        return [role for role in ROLES if role not in self.roles]


GM = DrumMap("gm", dict(GM_ROLES), "General MIDI percussion, the map every "
                                   "drum machine is described against")

SHIPPED = {"gm": GM}


def search_paths() -> list[str]:
    """Where a user's own maps are looked for, in order."""
    home = os.path.expanduser("~")
    return [os.path.join(home, ".humppa", "drummaps")]


def _clean_note(path: str, role: str, note) -> int:
    """A MIDI note is a whole number between 0 and 127, and nothing else.

    `int()` is not a check: it turns True into 1, 36.9 into 36 and "36" into 36,
    and the writer would then play a note nobody wrote down.
    """
    if isinstance(note, bool) or not isinstance(note, int):
        raise ValueError(f"{path}: {role} is {note!r}, not a whole MIDI note")
    if not 0 <= note <= 127:
        # the writer masks to seven bits, so 200 would quietly play as 72
        raise ValueError(f"{path}: {role} is {note}, outside the 0 to 127 a "
                         f"MIDI note has to be in")
    return note


def _read(path: str) -> DrumMap:
    with open(path) as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: a drum map is an object with a roles object "
                         f"in it, not {type(data).__name__}")
    raw = data.get("roles", {})
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: roles is {type(raw).__name__}, not an object "
                         f"of role to MIDI note")
    roles: dict[str, int] = {}
    for role, note in raw.items():
        if role not in ROLES:
            raise ValueError(f"{path}: unknown drum role {role!r}")
        roles[role] = _clean_note(path, role, note)
    if not roles:
        raise ValueError(f"{path}: no drum roles in this map")
    name = data.get("name", os.path.basename(path))
    note = data.get("note", "")
    if not isinstance(name, str) or not isinstance(note, str):
        raise ValueError(f"{path}: name and note have to be text")
    return DrumMap(name, {**GM_ROLES, **roles}, note)


def load(name_or_path: str) -> DrumMap:
    """A map by shipped name, by path, or by name in the user's own folder.

    A name is a name. It is looked for in the map folder and nowhere else, so
    `../somewhere` cannot read a file the user did not point at. A path is
    taken as a path only when it looks like one, which is the user saying
    "this file" rather than "this name".
    """
    if name_or_path in SHIPPED:
        return SHIPPED[name_or_path]
    looks_like_a_path = (os.sep in name_or_path
                         or (os.altsep and os.altsep in name_or_path)
                         or os.path.isabs(name_or_path))
    if looks_like_a_path:
        if not os.path.isfile(name_or_path):
            raise FileNotFoundError(f"no drum map at {name_or_path!r}")
        return _read(name_or_path)
    if name_or_path in ("", ".", "..") or name_or_path.startswith("."):
        raise ValueError(f"{name_or_path!r} is not a drum map name")
    candidates = [os.path.join(folder, f"{name_or_path}.json")
                  for folder in search_paths()]
    for path in candidates:
        if os.path.isfile(path):
            return _read(path)
    raise FileNotFoundError(
        f"no drum map called {name_or_path!r}: tried {', '.join(candidates)}")


def save(drum_map: DrumMap, path: str) -> str:
    for role, note in drum_map.roles.items():
        _clean_note(path, role, note)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "w") as handle:
        json.dump(drum_map.as_json(), handle, indent=2, sort_keys=True)
        handle.write("\n")
    return path


def _words(text: str) -> str:
    cleaned = str(text).lower()
    for ch in "_-()[]{},.;:/\\":
        cleaned = cleaned.replace(ch, " ")
    return " ".join(cleaned.split())


def match_pad(name: str) -> str | None:
    """The role a pad name belongs to, or None when it says nothing clear.

    Longest word first, so "open hat" is an open hat and not a hat, and "floor
    tom" is a floor tom and not a tom. Ties go to the earlier match in the name.
    """
    text = _words(name)
    if not text:
        return None
    padded = f" {text} "
    best: tuple[int, int, str] | None = None
    for role, words in WORDS.items():
        for word in words:
            needle = f" {word} "
            pos = padded.find(needle)
            if pos >= 0:
                score = (len(word), -pos, role)
                if best is None or score > best:
                    best = score
    return best[2] if best else None


def from_pad_names(names: list[str], name: str = "from the rack") -> tuple[DrumMap, list[str]]:
    """A map built from what the pads are called, plus the pads that said nothing.

    Pad `i` of the rack is written to note `i` from the bottom, which is how a
    Drum Rack assigns them: the first pad is C1 on the rack's own octave, and
    every pad above it is the next note.
    """
    roles: dict[str, int] = {}
    unmatched: list[str] = []
    for offset, pad in enumerate(names):
        note = 36 + offset          # the rack's first pad, C1, in GM numbers
        if note > 127:
            if str(pad).strip():
                unmatched.append(f"{pad} (pad {offset + 1}, note {note} out of range)")
            continue
        role = match_pad(pad)
        if role is None:
            if str(pad).strip():
                unmatched.append(f"{pad} (pad {offset + 1}, note {note})")
            continue
        roles.setdefault(role, note)
    if not roles:
        raise ValueError("none of the pad names matched a drum role")
    return DrumMap(name, {**GM_ROLES, **roles},
                   f"read from {len(names)} pad names, "
                   f"{len(unmatched)} of them matched nothing"), unmatched
