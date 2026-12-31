"""Ten instruments, each with the physics of how it is actually played.

The parameters here are the ones a part writer has to obey: register, how many
notes can sound at once, how long a note has to last, whether the same pitch can
be repeated while it rings, how far one hand can stretch, and whether the player
needs to breathe or change bow direction between notes.

`live_hint` is what to load in Live to hear it. It is a suggestion, not a check.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .fretboard import BASS, BASS5, CELLO, DOUBLE_BASS, GUITAR, Fretboard
from .fretboard import VIOLA as VIOLA_BOARD
from .fretboard import VIOLIN as VIOLIN_BOARD


@dataclass(frozen=True)
class Instrument:
    slug: str
    name: str
    role: str                 # what it usually plays
    lo: int                   # lowest comfortable note
    hi: int                   # highest comfortable note
    polyphony: int            # notes it can sound at once
    program: int | None    # General MIDI program, for the MIDI files
    model: str                # fretboard | keyboard | drums | percussion | bowed | brass
    live_hint: str
    board: Fretboard | None = None
    mono: bool = False
    min_dur: float = 0.1      # beats
    min_gap: float = 0.0      # beats of silence needed between notes
    retrigger: bool = True    # can the same pitch be hit again while it rings
    span: int = 24            # widest interval inside one hand / one chord
    velocity: tuple[int, int] = (70, 105)
    drawbars: bool = False    # the sound is a registration, not a velocity
    registration: str = ""    # which drawbar set it is pulled out to

    def fits(self, pitch: int) -> bool:
        return self.lo <= pitch <= self.hi

    def articulation(self, name: str) -> Instrument:
        """The same instrument played another way: bowed, or plucked.

        A bowed instrument is two instruments to write for. The bow takes two
        strings at once and needs room to turn around; a pluck is one note that
        decays, so it can be shorter and needs no daylight before the next one.
        Everything else, the register and the board, stays the same instrument.
        """
        if self.model != "bowed":
            raise ValueError(f"the {self.name} is not a bowed instrument, so it has "
                             f"no articulations")
        if name not in ARTICULATIONS:
            raise ValueError(f"the {self.name} has no articulation called {name!r}: "
                             f"it has {', '.join(ARTICULATIONS)}")
        return replace(self, name=f"{self.name}, {name}", **ARTICULATIONS[name])

    def vel(self, value: int) -> int:
        low, high = self.velocity
        return max(low, min(high, value))


# What changes when a bowed instrument is played another way. The register and
# the board do not: those are the instrument, this is the technique.
ARTICULATIONS = {
    "bowed": {"polyphony": 2, "min_dur": 0.4, "min_gap": 0.08, "retrigger": False},
    "pizzicato": {"polyphony": 1, "min_dur": 0.2, "min_gap": 0.0, "retrigger": False},
}

INSTRUMENTS = {
    "electric-guitar": Instrument(
        "electric-guitar", "electric guitar", "rhythm", 40, 84, 4, 30, "fretboard",
        "Electric Guitar (Core Library) or any amp sim", GUITAR, min_dur=0.25,
        span=12, velocity=(75, 115)),
    "acoustic-guitar": Instrument(
        "acoustic-guitar", "acoustic guitar", "rhythm", 40, 84, 5, 25, "fretboard",
        "Acoustic Guitar (Core Library)", GUITAR, min_dur=0.25, span=12,
        velocity=(60, 100)),
    "electric-bass": Instrument(
        "electric-bass", "electric bass", "bass", 28, 63, 1, 33, "fretboard",
        "Electric Bass (Core Library)", BASS, mono=False, min_dur=0.2,
        span=18, velocity=(85, 115)),
    "five-string-bass": Instrument(
        "five-string-bass", "five string bass", "bass", 23, 63, 1, 33, "fretboard",
        "Electric Bass (Core Library), low B engaged", BASS5, mono=False, min_dur=0.2,
        span=18, velocity=(85, 115)),
    "double-bass": Instrument(
        "double-bass", "double bass", "bass", 28, 55, 1, 32, "fretboard",
        "Upright Bass (Core Library)", DOUBLE_BASS, mono=False, min_dur=0.25,
        min_gap=0.02, span=12, velocity=(80, 110)),
    "cello": Instrument(
        "cello", "cello", "melody", 36, 73, 1, 42, "bowed",
        "Cello (Core Library)", CELLO, mono=True, min_dur=0.4, min_gap=0.08,
        retrigger=False, span=15, velocity=(70, 110)),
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
        velocity=(90, 90), drawbars=True, registration="full"),
    "strings": Instrument(
        "strings", "string section", "harmony", 48, 91, 5, 48, "bowed",
        "Orchestral Strings or String Ensemble", min_dur=1.0, min_gap=0.25,
        retrigger=False, span=24, velocity=(55, 95)),
    "brass": Instrument(
        "brass", "brass section", "melody", 45, 84, 4, 61, "brass",
        "Orchestral Brass or Brass Ensemble", min_dur=0.5, min_gap=0.25,
        retrigger=False, span=19, velocity=(70, 110)),
}

# The section is three players, not one patch: the cello that is already an
# instrument, and the violin and the viola on the same bowed machinery. They are
# not in INSTRUMENTS because a section is what you ask for; these are the voices
# it is written from, each with its own bow, its own neck and its own register.
VIOLIN = Instrument(
    "violin", "violin", "melody", 55, 91, 1, 40, "bowed",
    "Violin (Orchestral Strings)", VIOLIN_BOARD, mono=True, min_dur=0.4,
    min_gap=0.08, retrigger=False, span=15, velocity=(55, 100))
VIOLA = Instrument(
    "viola", "viola", "harmony", 48, 84, 1, 41, "bowed",
    "Viola (Orchestral Strings)", VIOLA_BOARD, mono=True, min_dur=0.4,
    min_gap=0.08, retrigger=False, span=15, velocity=(55, 95))
SECTION = {
    # the cello's own entry is a soloist: one loud voice. In a section it is the
    # bottom line, so it swells with the others instead of sitting at its floor.
    "cello": replace(INSTRUMENTS["cello"], velocity=(55, 100)),
    "viola": VIOLA,
    "violin": VIOLIN,
}


@dataclass(frozen=True)
class Registration:
    """A drawbar set: what the same chord sounds like pulled out differently.

    An organ has no dynamics to give it, so the registration is how a rock organ
    gets big: the octave coupler puts the chord an octave up, and a pulled-out
    fifth sits on top of it. The voice leading still writes the chord; the
    registration only decides how much of it is heard.
    """

    slug: str
    name: str
    octave: bool = False      # the octave above the chord is pulled out
    fifth: bool = False       # the fifth is added on top of the chord
    note: str = ""


REGISTRATIONS = {
    "full": Registration("full", "full drawbars", octave=True, fifth=True,
                         note="the octave coupler and the fifth on top: the rock setting"),
    "jazz": Registration("jazz", "jazz drawbars",
                         note="the chord as the voice leading wrote it, nothing doubled"),
}


def registration(instrument: Instrument, name: str) -> Instrument:
    """The same instrument pulled out to another drawbar set."""
    if not instrument.drawbars:
        raise ValueError(f"the {instrument.name} has no drawbars, so it has no "
                         f"registrations")
    if name not in REGISTRATIONS:
        raise ValueError(f"no registration called {name!r}: there is "
                         f"{', '.join(REGISTRATIONS)}")
    return replace(instrument, registration=name)


ORDER = ["electric-guitar", "acoustic-guitar", "electric-bass", "five-string-bass",
         "double-bass", "cello", "drum-kit",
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
