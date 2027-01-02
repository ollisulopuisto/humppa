"""Arrangement moves: what a whole band does together, not what one part plays.

A band is remembered for the bar where everybody stops and the bar where only
the bass is left. Both are silence put in the right place, so they are made by
taking notes away from parts that are already written and checked.

Use them on the grid, before `feel` moves notes off it: a downbeat played a
hair early would otherwise count as the end of the bar before. Nothing in the
band calls them yet.

`line` and `existing` are what the user played, and no move touches them.
"""
from __future__ import annotations

from dataclasses import replace

from .fretboard import Note

THEIRS = ("line", "existing")    # the user's own notes, never cut
CLICK = 0.05                     # beats; what is left of a cut note has to be longer
EPS = 1e-6


def _silence(notes: list[Note], start: float, end: float) -> list[Note]:
    """The notes with nothing sounding between start and end."""
    out: list[Note] = []
    for note in notes:
        if note.start >= end - EPS or note.end <= start + EPS:
            out.append(note)
        elif start - note.start > CLICK:
            out.append(replace(note, dur=start - note.start))
    return out


def _bar_start(bar: int, bar_len: float) -> float:
    if bar_len <= 0:
        raise ValueError(f"a bar has to have a length, got {bar_len}")
    if bar < 0:
        raise ValueError(f"bars count from 0, got {bar}")
    return bar * bar_len


def stop_bar(parts: dict[str, list[Note]], bar: int, beat: float,
             bar_len: float) -> dict[str, list[Note]]:
    """Everybody stops at a beat of the bar and comes back on the next downbeat."""
    start = _bar_start(bar, bar_len)
    if not 0 <= beat < bar_len:
        raise ValueError(f"beat {beat} is outside a bar of {bar_len} beats")
    return {role: list(notes) if role in THEIRS
            else _silence(notes, start + beat, start + bar_len)
            for role, notes in parts.items()}


def solo_role(parts: dict[str, list[Note]], role: str, bar: int,
              bar_len: float) -> dict[str, list[Note]]:
    """One player alone for a bar; what the others had ringing stops with them."""
    if role not in parts:
        raise KeyError(role)
    start = _bar_start(bar, bar_len)
    return {name: list(notes) if name == role or name in THEIRS
            else _silence(notes, start, start + bar_len)
            for name, notes in parts.items()}
