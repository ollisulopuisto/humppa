"""The players: one module per instrument role, plus the tools they share.

`humppa.parts` still exports everything the monolithic `parts.py` used to, so
`from . import parts as partsmod` and `from .parts import Part` keep working.
The writers are split so a new instrument is one new module, not a new section
of an 800-line file.
"""
from __future__ import annotations

from .bass import BASS_PATTERNS, bass_part
from .drums import (
    DRUM_PATTERNS,
    GHOST_BEATS,
    GHOST_VELOCITY,
    HIGH_LINE,
    OFFBEAT_HAT,
    SIXTEENTH_HAT,
    _follow_the_bass,
    _hat_lean,
    _line_is_high,
    drums_part,
)
from .guitar import guitar_part
from .keys import TOP_VOICE_LEAN, _registered, keys_part
from .melody import melody_part
from .percussion import SHAKER, TAMBOURINE, perc_part
from .shared import (
    EPS,
    Part,
    _fit_register,
    _metre_bass,
    _metre_beats,
    _take,
    _voicing,
    pick_placement,
    root_pitch,
)
from .sustain import _sung_here, sustain_part

__all__ = [
    "BASS_PATTERNS",
    "DRUM_PATTERNS",
    "EPS",
    "GHOST_BEATS",
    "GHOST_VELOCITY",
    "HIGH_LINE",
    "OFFBEAT_HAT",
    "SHAKER",
    "SIXTEENTH_HAT",
    "TAMBOURINE",
    "TOP_VOICE_LEAN",
    "Part",
    "_fit_register",
    "_follow_the_bass",
    "_hat_lean",
    "_line_is_high",
    "_metre_bass",
    "_metre_beats",
    "_registered",
    "_sung_here",
    "_take",
    "_voicing",
    "bass_part",
    "drums_part",
    "guitar_part",
    "keys_part",
    "melody_part",
    "perc_part",
    "pick_placement",
    "root_pitch",
    "sustain_part",
]
