"""How hard a thing is to play, as a number the arranger can choose with.

Musical choices are rarely unique: a chord can be voiced several ways, a note
can be taken on more than one string, a hand can move to a new position or stay
where it is. When the music does not decide, the hand should, and this module is
where the hand says what it thinks.

The cost is built from the things a player actually feels:

- a stretch inside the hand is cheap, a stretch past it is not playable at all
- an open string costs nothing to stop, a stopped note costs its fret
- a barre is one finger doing the work of several, and is paid for once
- moving the hand costs time it may not have, and a big instrument moves slower

Nothing here knows about chords or scales: it scores a grip (a set of pitches
on a board at one position) and a move (a position change over a gap of time),
so the bass, the guitar, the upright, the cello and the keyboard all ask the
same questions and get answers in the same units.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .fretboard import Fretboard

# What the cost of one thing is worth against another. These are the numbers the
# arranger argues with, so they are here in one place with their reasons.
FRET_COST = 0.05          # a fret is a finger's reach, and higher is harder
OPEN_COST = -0.15         # an open string is free to stop, and it rings
BARRE_COST = 0.6          # one finger across several strings, paid once
STRING_JUMP = 0.2         # a leap across strings is not a leap across the neck
KEYBOARD_SPAN = 12        # one hand on a keyboard spans an octave comfortably
KEYBOARD_STRETCH = 2.0    # a semitone past the span is a stretch, not a wall
KEYBOARD_MOVE = 0.1       # a keyboard moves more easily than a hand on a neck


@dataclass(frozen=True)
class Grip:
    """One way to take a set of pitches on one board, at one hand position."""
    board: Fretboard
    position: int
    placements: tuple[tuple[int, int, int], ...]     # (pitch, string, fret), lowest first

    @property
    def frets(self) -> list[int]:
        return [fret for _pitch, _string, fret in self.placements]

    @property
    def stopped(self) -> list[int]:
        return [fret for fret in self.frets if fret > 0]


def grip(board: Fretboard, pitches: list[int], position: int) -> Grip | None:
    """The fingering of these pitches at this hand position, or None if there is none.

    Every pitch gets the lowest string it can be taken on that keeps the hand
    where it is, and the whole grip is refused when a finger would have to leave
    the hand's window: a chord nobody can play is not a cheap chord.
    """
    placements: list[tuple[int, int, int]] = []
    used: set[int] = set()
    for pitch in sorted(pitches):
        best: tuple[int, int] | None = None
        for string in board.strings():
            if string in used:
                continue
            fret = pitch - board.tuning[string]
            if fret < 0 or fret > board.max_fret:
                continue
            if fret != 0 and not position <= fret <= position + board.span:
                continue
            best = (string, fret)
            break
        if best is None:
            return None
        used.add(best[0])
        placements.append((pitch, best[0], best[1]))
    return Grip(board, position, tuple(placements))


def cost(grip_value: Grip | None) -> float:
    """What this grip costs the hand. Lower is easier."""
    if grip_value is None:
        return float("inf")
    frets = grip_value.stopped
    if not frets:
        return OPEN_COST * len(grip_value.placements)
    total = FRET_COST * sum(fret - min(frets) for fret in frets)
    total += OPEN_COST * (len(grip_value.placements) - len(frets))
    total += BARRE_COST if _barre(grip_value) else 0.0
    total += STRING_JUMP * _string_jumps(grip_value)
    return total


def _barre(grip_value: Grip) -> bool:
    """One finger holding more than one string at the same fret."""
    by_fret: dict[int, int] = {}
    for _pitch, _string, fret in grip_value.placements:
        if fret:
            by_fret[fret] = by_fret.get(fret, 0) + 1
    return any(count > 1 for count in by_fret.values())


def _string_jumps(grip_value: Grip) -> int:
    strings = sorted(string for _pitch, string, _fret in grip_value.placements)
    return sum(1 for a, b in pairwise(strings) if b - a > 1)


def move_cost(board: Fretboard, from_position: int, to_position: int,
              gap_beats: float, bpm: float) -> float | None:
    """What it costs to move the hand, or None when there is no time to do it."""
    frets = abs(to_position - from_position)
    if not frets:
        return 0.0
    seconds = gap_beats * 60.0 / bpm
    reach = board.shift_rate * seconds
    if frets > reach:
        return None
    return frets / max(board.shift_rate, 1e-6)


def cheapest(options: list[Grip | None]) -> Grip | None:
    """The easiest of several ways to take the same music."""
    usable = [option for option in options if option is not None]
    if not usable:
        return None
    return min(usable, key=cost)


def within_keyboard_span(pitches: list[int], span: int = KEYBOARD_SPAN) -> bool:
    """Can one hand reach all of this without moving?"""
    if not pitches:
        return True
    return max(pitches) - min(pitches) <= span + KEYBOARD_STRETCH


def fold_into_span(pitches: list[int], span: int = KEYBOARD_SPAN + KEYBOARD_STRETCH
                   ) -> list[int]:
    """Bring a voicing wider than one hand into one hand, an octave at a time.

    The top note comes down first: a chord keeps its identity when its highest
    voice drops an octave, and loses it when the middle of the chord is
    rearranged. Every pitch class is kept, so what is heard is the same chord
    with the same notes in it, played by one hand.
    """
    out = sorted(pitches)
    for _ in range(6):
        if not out or max(out) - min(out) <= span:
            break
        out[-1] -= 12
        out = sorted(set(out))     # the same note twice is one note
    return out


def keyboard_cost(pitches: list[int], previous: list[int] | None = None) -> float:
    """What a voicing costs a keyboard player: the span, and the move to it."""
    if not pitches:
        return float("inf")
    span = max(pitches) - min(pitches)
    total = max(0, span - KEYBOARD_SPAN) * KEYBOARD_STRETCH
    if previous:
        total += KEYBOARD_MOVE * sum(
            min(abs(pitch - was) for was in previous) for pitch in pitches)
    return total
