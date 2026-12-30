"""Control profiles: what a technique means to a particular instrument.

`techniques.py` says what the hand does. What a synth should hear about it is a
different question, and the answer differs per plugin: one listens for a
controller, another for a key switch, a third wants nothing because it works
the move out from the notes themselves. So the mapping is data, and the
shipped default maps nothing at all:

    {"name": "modo-bass-2", "note": "where this came from",
     "map": {"slide": [{"type": "cc", "cc": 65, "value": 127}]}}

A message is one of:

    {"type": "cc", "cc": 65, "value": 127}          held for the note
    {"type": "note", "pitch": 24, "length": 0.1}    a key switch, 0.1 beats long

`hold` and `length` may be given to override how long the message lasts. A
user profile lives beside the shipped ones and is chosen by name or by path.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

KINDS = ("slide", "hammer", "pull", "shift", "accent")
DEFAULT_LENGTH = 0.1           # beats a key switch is held
DEFAULT_VELOCITY = 100


@dataclass(frozen=True)
class Control:
    """One MIDI message, at the beat it is sent."""
    beat: float
    payload: bytes


def _seven_bits(path: str, kind: str, field_name: str, value) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{path}: {kind} {field_name} is {value!r}, not a whole number")
    if not 0 <= value <= 127:
        raise ValueError(f"{path}: {kind} {field_name} is {value}, outside the 0 to "
                         f"127 a MIDI byte has to be in")
    return value


def _message(path: str, kind: str, message: dict, technique, channel: int) -> list[Control]:
    if not isinstance(message, dict):
        raise ValueError(f"{path}: {kind} has a {type(message).__name__} where a "
                         f"message object belongs")
    sort = message.get("type")
    start = technique.start
    if sort == "cc":
        number = _seven_bits(path, kind, "cc", message.get("cc"))
        value = _seven_bits(path, kind, "value", message.get("value", 127))
        hold = message.get("hold", technique.dur)
        return [Control(start, bytes([0xB0 | channel, number, value])),
                Control(start + hold, bytes([0xB0 | channel, number, 0]))]
    if sort == "note":
        pitch = _seven_bits(path, kind, "pitch", message.get("pitch"))
        velocity = _seven_bits(path, kind, "velocity", message.get("velocity", DEFAULT_VELOCITY))
        length = message.get("length", DEFAULT_LENGTH)
        return [Control(start, bytes([0x90 | channel, pitch, max(1, velocity)])),
                Control(start + length, bytes([0x80 | channel, pitch, 64]))]
    raise ValueError(f"{path}: {kind} has a message of type {sort!r}, and the only "
                     f"types there are is cc and note")


@dataclass(frozen=True)
class Profile:
    name: str
    map: dict[str, list[dict]] = field(default_factory=dict)
    note: str = ""

    def messages(self, techniques, channel: int = 0) -> list[Control]:
        """Every message the profile sends for these techniques, in time order."""
        out: list[Control] = []
        for technique in techniques:
            for message in self.map.get(technique.kind, ()):
                out.extend(_message(self.name, technique.kind, message, technique, channel))
        out.sort(key=lambda c: round(c.beat, 6))
        return out

    def as_json(self) -> dict:
        return {"name": self.name, "note": self.note, "map": dict(self.map)}


NONE = Profile("none", {}, "sends nothing: a plain MIDI file stays plain")

# MODO BASS 2's CONTROL page has a LEGATO SLIDE control, which listens on CC65
# by default and can be reassigned to a key switch. It fires on notes that
# overlap, and the speed of the slide follows the velocity of the second note.
# Two independent writeups agree on the CC65 default and the overlap; neither
# is the manual, and nothing here has been tried against the plugin.
MODO_BASS_2 = Profile(
    "modo-bass-2",
    {"slide": [{"type": "cc", "cc": 65, "value": 127}]},
    "IK Multimedia MODO BASS 2: CONTROL > LEGATO SLIDE on CC65, fired by "
    "overlapping notes. Untested against the plugin itself.")

SHIPPED = {profile.name: profile for profile in (NONE, MODO_BASS_2)}


def search_paths() -> list[str]:
    """Where a user's own profiles are looked for, in order."""
    return [os.path.join(os.path.expanduser("~"), ".humppa", "profiles")]


def _read(path: str) -> Profile:
    with open(path) as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: a profile is an object, not {type(data).__name__}")
    raw = data.get("map", {})
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: map is {type(raw).__name__}, not an object of "
                         f"technique to messages")
    mapping: dict[str, list[dict]] = {}
    for kind, messages in raw.items():
        if kind not in KINDS:
            raise ValueError(f"{path}: unknown technique {kind!r}")
        if not isinstance(messages, list):
            raise ValueError(f"{path}: {kind} is {type(messages).__name__}, not a list")
        for message in messages:
            # read every message now, so a bad file fails at load and not
            # halfway through writing a part
            _message(path, kind, message, _sample(kind), 0)
        mapping[kind] = messages
    name = data.get("name", os.path.basename(path))
    note = data.get("note", "")
    if not isinstance(name, str) or not isinstance(note, str):
        raise ValueError(f"{path}: name and note have to be text")
    return Profile(name, mapping, note)


def _sample(kind: str):
    from .techniques import Technique
    return Technique(0.0, 0, kind, "", 1.0)


def load(name_or_path: str) -> Profile:
    """A profile by shipped name, by path, or by name in the user's own folder.

    A name ending in .json is a path: the suffix is the user saying "this file",
    not "this name", and that is the rule drum maps use too. A path that is not
    a file, a directory that happens to be called mine.json, is a sentence about
    the path rather than an error from open().
    """
    if name_or_path in SHIPPED:
        return SHIPPED[name_or_path]
    if os.path.sep in name_or_path or name_or_path.endswith(".json"):
        if not os.path.isfile(name_or_path):
            raise FileNotFoundError(f"no control profile at {name_or_path!r}")
        return _read(name_or_path)
    for folder in search_paths():
        path = os.path.join(folder, f"{name_or_path}.json")
        if os.path.isfile(path):
            return _read(path)
    raise ValueError(f"no control profile called {name_or_path!r}: the shipped ones "
                     f"are {', '.join(sorted(SHIPPED))}, and a profile of your own "
                     f"is a .json file in {search_paths()[0]}")


def save(profile: Profile, path: str) -> str:
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "w") as handle:
        json.dump(profile.as_json(), handle, indent=2)
        handle.write("\n")
    return path
