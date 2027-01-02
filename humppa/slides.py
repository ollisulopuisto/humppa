"""Bass slides: one finger carries a note up or down the string into the next.

A slide is an overlap on one string, which is exactly what every check on the
way refuses and what the feel pass trims. So it is written last, like a strum:
the part is verified as separate notes and then played as a player would join
them.

It goes only where a hand could do it: two fretted notes that already touch on
one string, a few frets apart, nothing else ringing, and one finger able to play
both with the notes around them still in reach. And only now and then, because a
bassist who slides into everything is not sliding into anything.
"""
from __future__ import annotations

from dataclasses import replace

from . import fretboard as fb
from .fretboard import Fretboard, Note

OVERLAP = 0.06        # beats both notes sound: enough for a legato synth to hear
TOUCH = 0.1           # beats of daylight that still count as one move
MAX_FRETS = 5         # further than this is a leap with a noise in it
SPACING = 8.0         # beats from one slide to the next, at least
CONTEXT = 4           # notes either side that decide where the hand has to be


def _stopped_by(finger: int, note: Note, board: Fretboard) -> Note | None:
    """The same note under another finger, if the hand fits on the neck there."""
    position = note.fret - finger + 1
    if not 1 <= position <= board.max_fret - board.span:
        return None
    return replace(note, finger=finger, position=position)


def _one_finger(out: list[Note], index: int, board: Fretboard,
                bpm: float) -> tuple[Note, Note] | None:
    """The pair at index under one finger, if the notes around it still play.

    The finger that lands is tried first, because then the hand ends up where
    the rest of the line expects it. Otherwise the finger that leaves carries on.
    """
    note, target = out[index], out[index + 1]
    before = out[max(0, index - CONTEXT):index]
    after = out[index + 2:index + 2 + CONTEXT]

    def worse(was: list[Note], now: list[Note]) -> bool:
        return bool(set(fb.validate(board, now, bpm)) - set(fb.validate(board, was, bpm)))

    leaving = _stopped_by(target.finger, note, board)
    if leaving is not None and not worse([*before, note], [*before, leaving]):
        return leaving, target
    landing = _stopped_by(note.finger, target, board)
    if landing is not None and not worse([target, *after], [landing, *after]):
        return note, landing
    return None


def add(notes: list[Note], board: Fretboard, bpm: float) -> list[Note]:
    """The part with a slide in the places that take one, otherwise unchanged."""
    out = sorted(notes, key=lambda n: (n.start, n.pitch))
    last = -SPACING
    for index in range(len(out) - 1):
        note, target = out[index], out[index + 1]
        if (note.string < 0 or note.string != target.string
                or note.fret < 1 or target.fret < 1
                or not 1 <= abs(target.fret - note.fret) <= MAX_FRETS
                or not -1e-6 <= target.start - note.end <= TOUCH
                or target.start - last < SPACING - TOUCH):
            continue
        joined = target.start + min(OVERLAP, target.dur / 2)
        if any(other.start < joined and other.end > note.start
               for at, other in enumerate(out) if at not in (index, index + 1)):
            continue                  # the hand cannot leave a note it is holding
        pair = _one_finger(out, index, board, bpm)
        if pair is None:
            continue                  # the hand would not be there in time
        out[index] = replace(pair[0], dur=joined - note.start)
        out[index + 1] = pair[1]
        last = target.start
    return out
