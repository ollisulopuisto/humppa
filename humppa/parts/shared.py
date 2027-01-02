"""Shared helpers: the Part the writers fill, and the tools they pass notes through."""
from __future__ import annotations

from dataclasses import dataclass, field

from humppa.fretboard import Note
from humppa.harmony import Chord
from humppa.plan import Plan
from humppa.space import Space

EPS = 1e-6


@dataclass
class Part:
    name: str
    instrument: str
    notes: list[Note] = field(default_factory=list)
    channel: int = 0
    program: int | None = None
    drum: bool = False


def _metre_beats(plan: Plan, beats: tuple[float, ...]) -> tuple[float, ...]:
    """The places a part attacks in a bar of this metre.

    Four-four is the metre every pattern here was written in, so it is used as
    written. Any other metre is played on its own pulses, because a pattern is a
    set of places inside a bar and a bar of three beats has no beat 3.5.
    """
    if abs(plan.bar_len - 4.0) < 1e-9:
        return beats
    return tuple(beat for beat in plan.pulses() if beat < plan.bar_len - 1e-9)


def _metre_bass(plan: Plan) -> tuple[tuple[float, float, str], ...]:
    """A bassline for a bar that is not four beats: root, then fifth."""
    pulses = [beat for beat in plan.pulses() if beat < plan.bar_len - 1e-9]
    if not pulses:
        return ()

    def until(start: float, end: float) -> float:
        """Held to a sixteenth short of the next note, and never into it."""
        return min(end - start, max(0.5, end - start - 0.25))

    ends = [*pulses[1:], plan.bar_len]
    events = [(pulses[0], until(pulses[0], ends[0]), "root")]
    if len(pulses) > 1:
        # the fifth fills the middle of the bar, up to the approach if there is one,
        # and right into it: that step is one move of the hand
        dur = (pulses[-1] - pulses[1] if len(pulses) > 2
               else until(pulses[1], plan.bar_len))
        events.append((pulses[1], dur, "fifth"))
    if len(pulses) > 2:
        events.append((pulses[-1], min(0.5, plan.bar_len - pulses[-1]), "approach"))
    return tuple(events)


def root_pitch(pc: int, lo: int, hi: int, near: int | None = None) -> int:
    options = [p for p in range(lo, hi + 1) if p % 12 == pc]
    if not options:
        return lo
    if near is None:
        return options[0]
    return min(options, key=lambda p: abs(p - near))


def _voicing(chord: Chord, lo: int, hi: int, near: int | None = None,
             sevenths: bool = False) -> list[int]:
    root = root_pitch(chord.root, lo, hi, near)
    notes = [root]
    for pc in chord.pcs[1:]:
        for pitch in (root + ((pc - chord.root) % 12),
                      root + ((pc - chord.root) % 12) + 12):
            if pitch <= hi:
                notes.append(pitch)
                break
    if sevenths and len(chord.pcs) > 3:
        seventh = root + ((chord.pcs[3] - chord.root) % 12) + 12
        if seventh <= hi:
            notes.append(seventh)
    return sorted(set(notes))


def pick_placement(board, state, gap, bpm, pitches, last_string=None, prefer_pos=None):
    cands = []
    for pitch in pitches:
        cands.extend(board.placements(pitch, state, gap, bpm, last_string))
    if not cands:
        return None
    if prefer_pos is not None:
        exact = [c for c in cands if c.position == prefer_pos]
        if exact:
            cands = exact
    return min(cands, key=lambda c: (c.cost, c.pitch))


def _fit_register(notes: list[int], space: Space, start: float, dur: float,
                  lo: int, hi: int) -> list[int]:
    """Move a whole voicing an octave to the register with the most room."""
    if not notes:
        return notes
    best = None
    for shift in (0, -12, 12, -24, 24):
        moved = [p + shift for p in notes]
        if min(moved) < lo or max(moved) > hi:
            continue
        clearance = min(space.gaps(moved, start, dur))
        score = (clearance, -abs(shift))
        if best is None or score > best[0]:
            best = (score, moved)
    return best[1] if best else notes


def _take(space: Space, notes: list[int], start: float, dur: float,
          centre: int | None = None, need: int = 2, hi: int = 96, lo: int = 0,
          below: int | None = None) -> list[int]:
    """Keep the notes of a voicing that are not sitting on top of someone else.

    A voice that collides is moved an octave, and `below` is the ceiling it may
    not cross: a choir moves down, because moving up would put it over the line
    it is singing under.
    """
    kept = []
    for pitch, gap in zip(notes, space.gaps(notes, start, dur), strict=False):
        if gap < 1:
            if below is None:
                moved = pitch + 12
                if moved <= hi and space.gaps([moved], start, dur)[0] >= 1:
                    kept.append(moved)
                continue
            for candidate in (pitch - 12, pitch + 12):
                if not lo <= candidate <= hi or candidate >= below:
                    continue
                if space.gaps([candidate], start, dur)[0] >= 1:
                    kept.append(candidate)
                    break
            continue
        kept.append(pitch)
    if not kept:
        chosen = space.choose(notes, start, dur, centre, need)
        return [chosen] if chosen is not None else []
    return sorted(set(kept))
