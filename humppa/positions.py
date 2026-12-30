"""Phrase-level fingering: plan the hand for the whole phrase, not one note at a time.

Greedy placement picks the cheapest note now and can strand the hand where the
next bar is unreachable. This plans the sequence: every candidate position is a
state, every move costs the shift it needs, and a move that cannot be made in the
time available is not allowed at all.
"""
from __future__ import annotations

from dataclasses import replace

from .fretboard import Candidate, Fretboard, HandState, Note

DROP_COST = 40.0        # cheaper to leave a note out than to play it impossible


def _candidates(board: Fretboard, pitch: int) -> list[Candidate]:
    out = []
    for string in board.strings():
        fret = board.fret(pitch, string)
        if fret < 0 or fret > board.max_fret:
            continue
        if fret == 0:
            out.append(Candidate("", pitch, string, 0, 0, 1, 0, 0.0, ("open",)))
            continue
        first = max(1, fret - board.span)
        last = min(fret, board.max_fret - board.span)
        for position in range(first, last + 1):
            finger = board.finger_for(fret, position)
            if 1 <= finger <= 4:
                out.append(Candidate("", pitch, string, fret, finger, position, 0, 0.0))
    return out


def _budget(board: Fretboard, gap_beats: float, bpm: float) -> int:
    return HandState(position=1).shift_budget(gap_beats, bpm, board.shift_rate)


def plan(events: list[tuple[float, float, int]], board: Fretboard, bpm: float,
         start_position: int = 5) -> list[Candidate | None]:
    """(start, dur, pitch) in, one placement per event out (None if unplayable)."""
    if not events:
        return []

    # cost[position] = (total, path)
    states: dict[int, tuple[float, list[Candidate | None]]] = {start_position: (0.0, [])}
    previous_end = events[0][0]

    for _index, (start, dur, pitch) in enumerate(events):
        gap = start - previous_end
        budget = _budget(board, gap, bpm)
        options = _candidates(board, pitch)
        best: dict[int, tuple[float, list[Candidate | None]]] = {}

        for position, (cost, path) in states.items():
            for candidate in options:
                shift = abs(candidate.position - position)
                if candidate.fret != 0 and shift > budget:
                    continue
                move = 2.0 * shift + 0.05 * candidate.fret
                if candidate.finger == 0:
                    move -= 0.1
                if path and path[-1] is not None and path[-1].string != candidate.string:
                    move += 0.25
                total = cost + move
                # an open string leaves the hand where it is, so it inherits the position
                key = candidate.position if candidate.fret != 0 else position
                stored = candidate if candidate.fret != 0 else replace(candidate, position=key)
                if key not in best or total < best[key][0]:
                    best[key] = (total, [*path, stored])
            # leaving the note out is always possible, and keeps the hand where it is
            if position not in best or cost + DROP_COST < best[position][0]:
                best[position] = (cost + DROP_COST, [*path, None])

        # the drop above always leaves one state per position, so `best` is
        # never empty here; a fallback branch used to sit at this point keyed on
        # a single position, which would have thrown the other states away
        states = best
        previous_end = start + dur

    _, path = min(states.values(), key=lambda item: item[0])
    return path


def to_notes(events: list[tuple[float, float, int, int, str]], placements: list[Candidate | None],
             role_of: list[str] | None = None) -> list[Note]:
    """Turn planned placements back into notes, keeping each event's duration."""
    notes: list[Note] = []
    for index, placement in enumerate(placements):
        if placement is None:
            continue
        start, dur, _pitch, velocity, role = events[index]
        notes.append(placement.note(start, dur, role=role, velocity=velocity))
    return notes
