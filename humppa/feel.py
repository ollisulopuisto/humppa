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

# Where a section stops being loud enough to lock, and where it starts to breathe
TIGHT = 0.7
LOOSE = 0.5


def _clamp_same_string(notes: list[Note]) -> list[Note]:
    """Trim any jittered note so it cannot overlap the next note on the same string."""
    if not notes or not any(n.string >= 0 for n in notes):
        return notes
    ordered = sorted(notes, key=lambda n: (n.start, n.pitch))
    last_on_string: dict[int, int] = {}
    for idx, note in enumerate(ordered):
        if note.string < 0:
            continue
        prev_idx = last_on_string.get(note.string)
        if prev_idx is not None:
            prev = ordered[prev_idx]
            if note.start > prev.start + 1e-6 and prev.start + prev.dur > note.start - 1e-4:
                ordered[prev_idx] = Note(
                    pitch=prev.pitch, start=prev.start,
                    dur=max(0.05, note.start - prev.start - 1e-4),
                    string=prev.string, fret=prev.fret, finger=prev.finger,
                    position=prev.position, velocity=prev.velocity,
                    role=prev.role, source=prev.source,
                )
        last_on_string[note.string] = idx
    return ordered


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
    return _clamp_same_string([
        Note(pitch=note.pitch, start=max(0.0, note.start + beats), dur=note.dur,
             string=note.string, fret=note.fret, finger=note.finger,
             position=note.position, velocity=note.velocity,
             role=note.role, source=note.source)
        for note in notes
    ])


def by_section(notes: list[Note], plan, amount: float = 0.12, swing: float = 0.0,
               seed: int = 7) -> list[Note]:
    """Play each section the way it asks to be played: tight or loose.

    A loud section is the one the band pushes through, so it is played tight: a
    fifth of the drift and half the swing it was given. A quiet one is where it
    breathes, so it drifts half again as much and keeps the swing. A section
    between the two gets the drift and swing it was asked for.

    Each bar is seeded on its own, so a section keeps one coherent drift instead
    of every note wandering; that also means this is not the same as one flat
    pass over the whole part, even in a middle section.
    """
    if not notes:
        return notes
    out: list[Note] = []
    by_bar: dict[int, list[Note]] = {}
    for note in notes:
        by_bar.setdefault(int(note.start // plan.bar_len + 1e-6), []).append(note)
    for bar in sorted(by_bar):
        section = plan.section_of(min(bar, plan.bars - 1))
        if section.energy >= TIGHT:
            factor, swung = 0.2, swing * 0.5
        elif section.energy < LOOSE:
            factor, swung = 1.5, swing
        else:
            factor, swung = 1.0, swing
        out.extend(humanise(by_bar[bar], amount=amount * factor, swing=swung,
                            seed=seed + bar, bar_len=plan.bar_len))
    return _clamp_same_string(out)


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
    return _clamp_same_string(out)
