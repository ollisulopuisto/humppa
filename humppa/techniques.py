"""What the hand does between two notes, named.

Nothing here is invented: a note that already has a string, a fret and a hand
position was placed by the fretboard, so the move between two of them is
already decided. This module only reads that decision out loud, as a name a
control profile can map to a MIDI message.

A part with no placement, like the keyboard's or the drums', gets nothing: the
absence of a string is the absence of a technique, not a reason to guess.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .fretboard import Note

EPS = 1e-6
ACCENT_VELOCITY = 100          # a note this hard is meant to be heard
HAMMER_FRETS = 2               # a step this small needs no help from the other hand


@dataclass(frozen=True)
class Technique:
    """One thing the hand does, at the note it happens to."""
    start: float
    pitch: int
    kind: str                  # slide, hammer, pull, shift, accent
    detail: str = ""
    dur: float = 0.0           # how long the note sounds, for a control to follow

    def __str__(self) -> str:
        return f"{self.kind} at beat {self.start:g}" + (f" ({self.detail})" if self.detail else "")


def _placed(note: Note) -> bool:
    return note.string >= 0 and note.fret >= 0


def _between(previous: Note, note: Note) -> list[Technique]:
    out: list[Technique] = []
    if _placed(previous) and _placed(note) and previous.string == note.string:
        move = note.fret - previous.fret
        detail = f"string {note.string}, fret {previous.fret} to {note.fret}"
        if move and note.start < previous.end - EPS:
            # the first note is still sounding: one finger, one string, and the
            # pitch changes under it
            out.append(Technique(note.start, note.pitch, "slide", detail, note.dur))
        elif move and abs(move) <= HAMMER_FRETS:
            out.append(Technique(note.start, note.pitch,
                                 "hammer" if move > 0 else "pull", detail, note.dur))
    if (previous.position >= 0 and note.position >= 0
            and previous.position != note.position):
        out.append(Technique(note.start, note.pitch, "shift",
                             f"hand {previous.position} to {note.position}", note.dur))
    return out


def annotate(notes: list[Note], bpm: float) -> list[Technique]:
    """Every technique in the part, in the order it is played."""
    del bpm                      # the rules read the notes, not the tempo
    ordered = sorted(notes, key=lambda n: (round(n.start, 6), n.pitch))
    out = [Technique(note.start, note.pitch, "accent", f"velocity {note.velocity}",
                     note.dur)
           for note in ordered if note.velocity >= ACCENT_VELOCITY]
    for previous, note in pairwise(ordered):
        if abs(note.start - previous.start) < EPS:
            continue             # the same chord, not a move
        out.extend(_between(previous, note))
    out.sort(key=lambda t: (round(t.start, 6), t.pitch, t.kind))
    return out
