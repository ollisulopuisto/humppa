"""Ten instruments, each with the physics of how it is actually played.

The parameters here are the ones a part writer has to obey: register, how many
notes can sound at once, how long a note has to last, whether the same pitch can
be repeated while it rings, how far one hand can stretch, and whether the player
needs to breathe or change bow direction between notes.

`live_hint` is what to load in Live to hear it. It is a suggestion, not a check.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .fretboard import BASS, GUITAR, Fretboard


@dataclass(frozen=True)
class Instrument:
    slug: str
    name: str
    role: str                 # what it usually plays
    lo: int                   # lowest comfortable note
    hi: int                   # highest comfortable note
    polyphony: int            # notes it can sound at once
    program: Optional[int]    # General MIDI program, for the MIDI files
    model: str                # fretboard | keyboard | drums | percussion | bowed | brass
    live_hint: str
    board: Optional[Fretboard] = None
    mono: bool = False
    min_dur: float = 0.1      # beats
    min_gap: float = 0.0      # beats of silence needed between notes
    retrigger: bool = True    # can the same pitch be hit again while it rings
    span: int = 24            # widest interval inside one hand / one chord
    velocity: tuple[int, int] = (70, 105)

    def fits(self, pitch: int) -> bool:
        return self.lo <= pitch <= self.hi

    def vel(self, value: int) -> int:
        low, high = self.velocity
        return max(low, min(high, value))


INSTRUMENTS = {
    "electric-guitar": Instrument(
        "electric-guitar", "electric guitar", "rhythm", 40, 76, 4, 30, "fretboard",
        "Electric Guitar (Core Library) or any amp sim", GUITAR, min_dur=0.25,
        span=12, velocity=(75, 115)),
    "acoustic-guitar": Instrument(
        "acoustic-guitar", "acoustic guitar", "rhythm", 40, 76, 5, 25, "fretboard",
        "Acoustic Guitar (Core Library)", GUITAR, min_dur=0.25, span=12,
        velocity=(60, 100)),
    "electric-bass": Instrument(
        "electric-bass", "electric bass", "bass", 28, 45, 1, 33, "fretboard",
        "Electric Bass (Core Library)", BASS, mono=False, min_dur=0.2,
        span=18, velocity=(85, 115)),
    "drum-kit": Instrument(
        "drum-kit", "drum kit", "drums", 0, 127, 4, None, "drums",
        "Drum Rack with a Session Drums kit", min_dur=0.1, velocity=(70, 120)),
    "percussion": Instrument(
        "percussion", "percussion", "rhythm", 0, 127, 2, None, "percussion",
        "Percussion / Latin Percussion pack", min_dur=0.1, velocity=(50, 95)),
    "piano": Instrument(
        "piano", "piano", "harmony", 36, 96, 10, 0, "keyboard",
        "Grand Piano (Core Library)", min_dur=0.1, span=19, velocity=(50, 110)),
    "electric-piano": Instrument(
        "electric-piano", "electric piano", "harmony", 36, 96, 10, 4, "keyboard",
        "Electric (Core Library)", min_dur=0.1, span=19, velocity=(45, 100)),
    "organ": Instrument(
        "organ", "organ", "harmony", 36, 96, 10, 16, "keyboard",
        "Drawbar organ rack or Analog", min_dur=0.25, span=19,
        velocity=(90, 90)),
    "strings": Instrument(
        "strings", "string section", "harmony", 48, 91, 5, 48, "bowed",
        "Orchestral Strings or String Ensemble", min_dur=1.0, min_gap=0.25,
        retrigger=False, span=24, velocity=(55, 95)),
    "brass": Instrument(
        "brass", "brass section", "melody", 45, 84, 4, 61, "brass",
        "Orchestral Brass or Brass Ensemble", min_dur=0.5, min_gap=0.25,
        retrigger=False, span=19, velocity=(70, 110)),
}

ORDER = ["electric-guitar", "acoustic-guitar", "electric-bass", "drum-kit",
         "percussion", "piano", "electric-piano", "organ", "strings", "brass"]

ROLES = ("bass", "rhythm", "harmony", "melody", "drums")


def instrument_for(role: str, name: str | None = None) -> Instrument:
    if name:
        key = name.strip().lower().replace(" ", "-")
        if key in INSTRUMENTS:
            return INSTRUMENTS[key]
        for instrument in INSTRUMENTS.values():
            if instrument.name == name.strip().lower():
                return instrument
        raise SystemExit(f"unknown instrument {name!r}; try one of "
                         f"{', '.join(ORDER)}")
    for slug in ORDER:
        if INSTRUMENTS[slug].role == role:
            return INSTRUMENTS[slug]
    raise SystemExit(f"unknown role {role!r}; try one of {', '.join(ROLES)}")
