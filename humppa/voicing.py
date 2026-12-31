"""Voice leading: the next chord is chosen by how little it has to move.

Every voice looks for the nearest note of the new chord, common tones stay put,
and a voice that would collide with its neighbour is pushed to the next chord
tone rather than doubled.
"""
from __future__ import annotations

from .harmony import Chord


def _nearest(pitch: int, pcs: set[int], lo: int, hi: int) -> int | None:
    for distance in range(13):
        for candidate in (pitch - distance, pitch + distance):
            if lo <= candidate <= hi and candidate % 12 in pcs:
                return candidate
    return None


def _spread(voices: list[int], pcs: set[int], lo: int, hi: int) -> list[int]:
    """Two voices on one note: lift the upper one to the next free chord tone."""
    out: list[int] = []
    for pitch in voices:
        candidate = pitch
        for _ in range(12):
            if candidate not in out and lo <= candidate <= hi:
                break
            candidate += 1
            while candidate % 12 not in pcs and candidate <= hi:
                candidate += 1
        out.append(min(candidate, hi))
    return sorted(out)


def lead(previous: list[int] | None, chord: Chord, lo: int, hi: int,
         voices: int = 4, keep_root: bool = True) -> list[int]:
    """A voicing for this chord that moves as little as possible from the last."""
    pcs = set(chord.pcs)
    if not previous:
        root = chord.root
        while root < lo:
            root += 12
        notes = [root]
        for interval in chord.intervals[1:]:
            pitch = root + interval
            if pitch <= hi:
                notes.append(pitch)
        while len(notes) < voices:
            extra = notes[-1] + 12
            if extra > hi:
                break
            notes.append(extra)
        return sorted(notes[:max(3, min(voices, len(notes)))])

    moved = []
    for pitch in previous:
        target = _nearest(pitch, pcs, lo, hi)
        moved.append(target if target is not None else pitch)
    moved = _spread(sorted(moved), pcs, lo, hi)

    if keep_root and not any(pitch % 12 == chord.root for pitch in moved):
        anchor = _nearest(moved[0], {chord.root}, lo, hi)
        if anchor is not None:
            moved[0] = anchor
            moved = _spread(sorted(moved), pcs, lo, hi)

    if len(moved) > voices:
        moved = moved[:voices]
    return sorted(moved)


# the plain voicing, under another name: choir() has a `lead` argument, and a
# parameter called lead would shadow the function of the same name
_plain = lead


def choir(previous: list[int] | None, chord: Chord, lo: int, hi: int,
          voices: int = 3, lead: int | None = None) -> list[int]:
    """A block of voices under the line, the way Queen stacked them.

    The line is the lead singer, so the harmony sits below it: the top voice is
    the nearest chord tone at least a third under the lead, the rest fill in
    underneath, no two voices closer than a third, the whole block inside an
    octave, and every voice as near to where it was as the chord allows.
    """
    if lead is None:
        return _plain(previous, chord, lo, hi, voices)
    pcs = set(chord.pcs)
    # never on or above the singer, and never a second under either: a low line
    # at the bottom of the range gets the harmony below it, or nothing at all
    ceiling = min(hi, lead - 3)
    top = None
    for distance in range(ceiling - lo + 1):
        candidate = ceiling - distance
        if candidate >= lo and candidate % 12 in pcs:
            top = candidate
            break
    if top is None:
        return []

    notes = [top]
    floor = max(lo, top - 12)
    for index in range(1, voices):
        want = (previous[-1 - index] if previous and len(previous) > index
                else top - 4 * index)
        best = None
        for pitch in range(top - 3, floor - 1, -1):
            if pitch % 12 not in pcs:
                continue
            if any(abs(pitch - other) < 3 for other in notes):
                continue
            if best is None or abs(pitch - want) < abs(best - want):
                best = pitch
        if best is None:
            break
        notes.append(best)
    if len(notes) < voices:
        # no room under the line: fill upwards, but still under the singer
        for pitch in range(top + 3, min(hi, lead - 3) + 1):
            if len(notes) >= voices:
                break
            if pitch % 12 in pcs and all(abs(pitch - other) >= 3 for other in notes):
                notes.append(pitch)
    return sorted(notes)


def motion(previous: list[int] | None, following: list[int]) -> list[int]:
    """How far each voice travelled, for the report and the tests."""
    if not previous:
        return []
    count = min(len(previous), len(following))
    return [abs(a - b) for a, b in zip(sorted(previous)[:count],
                                      sorted(following)[:count], strict=False)]
