"""Feel: the part stops being grid-perfect.

Velocity is curved rather than linear, notes drift a few milliseconds off the
grid, offbeat eighths can swing, and a chord can roll. The parameter set follows
adriank1410/harmonia-m4l (MIT): velocityCurve, humanize, strumMs. See
THIRD_PARTY_NOTICES.md.

Applied after the checks, like the acoustic strum: the part is verified on the
grid and then played like a person would.
"""
from __future__ import annotations

import math
import random

from .fretboard import Note

MAX_OFFSET = 0.0625      # a sixteenth of a beat: a pocket is milliseconds


def offset(notes: list[Note], beats: float) -> list[Note]:
    """Move a whole part a little earlier or later, and change nothing else.

    This is the pocket parameter: the kick a hair ahead of the beat, the bass a
    hair behind it. It is applied after the checks, like everything else here,
    so the part is verified where the grid says it is and then played where the
    player would have put it.
    """
    if not beats:
        return notes
    if not math.isfinite(beats) or abs(beats) > MAX_OFFSET:
        raise ValueError(f"an offset of {beats:g} beats is not a pocket: this moves a "
                         f"whole part, and the most a pocket is worth is "
                         f"{MAX_OFFSET:g} of a beat")
    return [Note(pitch=note.pitch, start=max(0.0, note.start + beats), dur=note.dur,
                 string=note.string, fret=note.fret, finger=note.finger,
                 position=note.position, velocity=note.velocity,
                 role=note.role, source=note.source)
            for note in notes]


def humanise(notes: list[Note], amount: float = 0.15, swing: float = 0.0,
             curve: float = -0.2, seed: int = 7, bar_len: float = 4.0,
             strum: float = 0.0) -> list[Note]:
    if not notes or (amount <= 0 and swing <= 0 and strum <= 0 and curve == 0):
        return notes
    rng = random.Random(seed)
    out: list[Note] = []
    for note in sorted(notes, key=lambda n: (n.start, n.pitch)):
        start = note.start
        if swing:
            eighth = note.start % 1.0
            if abs(eighth - 0.5) < 1e-6:
                start += swing * 0.12
        if amount:
            start += (rng.random() - 0.5) * 0.02 * amount
        velocity = note.velocity
        if curve:
            velocity = round(127 * (max(1, velocity) / 127.0) ** (1.0 + curve))
        out.append(Note(pitch=note.pitch, start=start, dur=note.dur,
                        string=note.string, fret=note.fret, finger=note.finger,
                        position=note.position,
                        velocity=max(1, min(127, velocity)),
                        role=note.role, source=note.source))

    if strum > 0:
        grouped: dict[float, list[Note]] = {}
        for note in out:
            grouped.setdefault(round(note.start, 4), []).append(note)
        out = []
        for start in sorted(grouped):
            for index, note in enumerate(sorted(grouped[start], key=lambda n: n.pitch)):
                offset = index * strum
                out.append(Note(pitch=note.pitch, start=note.start + offset,
                                dur=max(0.05, note.dur - offset),
                                string=note.string, fret=note.fret,
                                finger=note.finger, position=note.position,
                                velocity=note.velocity, role=note.role,
                                source=note.source))
    return sorted(out, key=lambda n: (n.start, n.pitch))
