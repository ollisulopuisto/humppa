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
LEGATO_GAP = 0.1               # beats; a step this soon after the last note on that
                               # string is one move, later than that is two notes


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


def _on_the_string(earlier: Note, note: Note) -> list[Technique]:
    """What the fretting hand does between two notes on one string."""
    if not (_placed(earlier) and _placed(note)) or earlier.string != note.string:
        return []
    if abs(note.start - earlier.start) < EPS:
        return []                     # the same chord, not a move
    move = note.fret - earlier.fret
    if not move:
        return []                     # the same fret hit again is not a move either
    detail = f"string {note.string}, fret {earlier.fret} to {note.fret}"
    if note.start < earlier.end - EPS:
        # the first note is still sounding: one finger, one string, and the
        # pitch changes under it
        return [Technique(note.start, note.pitch, "slide", detail, note.dur)]
    if note.start - earlier.end <= LEGATO_GAP + EPS and abs(move) <= HAMMER_FRETS:
        # the finger only just left the string, so the step is played with it
        # rather than picked again
        return [Technique(note.start, note.pitch,
                          "hammer" if move > 0 else "pull", detail, note.dur)]
    return []


def annotate(notes: list[Note], bpm: float) -> list[Technique]:
    """Every technique in the part, in the order it is played."""
    del bpm                      # the rules read the notes, not the tempo
    ordered = sorted(notes, key=lambda n: (round(n.start, 6), n.pitch))
    # an accent is how a note is struck on an instrument with a hand; a part
    # with no placement has no hand, and this module says it gets nothing
    out = [Technique(note.start, note.pitch, "accent", f"velocity {note.velocity}",
                     note.dur)
           for note in ordered
           if note.velocity >= ACCENT_VELOCITY and _placed(note)]
    # The hand moves along the neck in global time order, so a shift is read
    # from the note before it. A string move is read from the last note on that
    # same string: a note on another string does not take the finger off this
    # one, and treating the global neighbour as the pair made a slide vanish
    # whenever the line crossed strings in the middle of it.
    last_on_string: dict[int, Note] = {}
    for previous, note in pairwise(ordered):
        if (abs(note.start - previous.start) >= EPS
                and previous.position >= 0 and note.position >= 0
                and previous.position != note.position):
            out.append(Technique(note.start, note.pitch, "shift",
                                 f"hand {previous.position} to {note.position}", note.dur))
    for note in ordered:
        if _placed(note):
            earlier = last_on_string.get(note.string)
            if earlier is not None:
                out.extend(_on_the_string(earlier, note))
            last_on_string[note.string] = note
    out.sort(key=lambda t: (round(t.start, 6), t.pitch, t.kind))
    return out
