"""The hand.

A four-string bass in standard tuning, one finger per fret, a four-fret window
under the hand at any moment, and a speed limit on how fast the hand can move.

Everything the language model is allowed to pick comes out of this module, so a
picked note is playable by construction: it already has a string, a fret, a
finger and a hand position that the model did not get to invent.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise

TUNING = (28, 33, 38, 43)          # E1 A1 D2 G2
STRING_NAMES = ("E", "A", "D", "G")
MAX_FRET = 20
SPAN = 3                            # index finger on fret p, pinky on p+3
SHIFT_FRETS_PER_SEC = 10.0          # how fast the whole hand can travel
MIN_SHIFT_GAP_S = 0.08              # a move needs at least this much daylight

_PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def pitch_name(pitch: int) -> str:
    return f"{_PITCH_NAMES[pitch % 12]}{pitch // 12 - 1}"


def finger_for(fret: int, position: int) -> int:
    """1-4 for a stopped note, 0 for an open string."""
    if fret == 0:
        return 0
    return fret - position + 1


@dataclass(frozen=True)
class Note:
    pitch: int
    start: float          # beats from the top of the clip
    dur: float            # beats
    string: int
    fret: int
    finger: int
    position: int
    role: str = "line"    # line | flourish | approach
    source: str = "code"  # code | llm

    @property
    def end(self) -> float:
        return self.start + self.dur

    def label(self) -> str:
        return f"{pitch_name(self.pitch)} {STRING_NAMES[self.string]}{self.fret} f{self.finger}"


@dataclass(frozen=True)
class HandState:
    position: int = 5
    held: tuple[Note, ...] = ()

    @property
    def busy(self) -> dict[int, Note]:
        return {n.finger: n for n in self.held if n.finger > 0}

    @property
    def free_fingers(self) -> tuple[int, ...]:
        taken = set(self.busy)
        return tuple(f for f in (1, 2, 3, 4) if f not in taken)

    def shift_budget(self, gap_beats: float, bpm: float) -> int:
        """Frets the hand can travel in the gap. Zero while a note is ringing."""
        if self.held:
            return 0
        gap_s = max(0.0, gap_beats) * 60.0 / bpm
        if gap_s < MIN_SHIFT_GAP_S:
            return 0
        return max(1, int(gap_s * SHIFT_FRETS_PER_SEC))


@dataclass(frozen=True)
class Candidate:
    cid: str
    pitch: int
    string: int
    fret: int
    finger: int
    position: int
    shift: int
    cost: float
    tags: tuple[str, ...] = ()

    def note(self, start: float, dur: float, role: str = "flourish",
             source: str = "code") -> Note:
        return Note(pitch=self.pitch, start=start, dur=dur, string=self.string,
                    fret=self.fret, finger=self.finger, position=self.position,
                    role=role, source=source)

    def label(self) -> str:
        return f"{pitch_name(self.pitch)} {STRING_NAMES[self.string]}{self.fret} f{self.finger}"


def _cost(fret: int, finger: int, shift: int, string: int,
          last_string: int | None) -> float:
    cost = 2.0 * shift
    cost += 0.15 * max(0, fret - 7)      # further up the neck is a little harder
    cost += 0.05 * fret                  # and closer to the nut is a little easier
    if last_string is not None and string != last_string:
        cost += 0.25 if abs(string - last_string) == 1 else 0.5
    if finger == 0:
        cost -= 0.10                     # open strings are free
    return cost


def placements(pitch: int, state: HandState, gap_beats: float, bpm: float,
               last_string: int | None = None) -> list[Candidate]:
    """Every way this hand could play this pitch right now, cheapest first."""
    out: list[Candidate] = []
    budget = state.shift_budget(gap_beats, bpm)
    busy = set(state.busy)

    for string in range(4):
        fret = pitch - TUNING[string]
        if fret < 0 or fret > MAX_FRET:
            continue

        if fret == 0:
            out.append(Candidate("", pitch, string, 0, 0, state.position, 0,
                                 _cost(0, 0, 0, string, last_string), ("open",)))
            continue

        if state.held:
            positions = [state.position]
        else:
            lo = max(1, fret - SPAN)
            hi = min(fret, MAX_FRET - SPAN)
            if lo > hi:
                continue
            positions = [p for p in range(lo, hi + 1)
                         if abs(p - state.position) <= budget]
            positions.sort(key=lambda p: abs(p - state.position))
            positions = positions[:2]

        for position in positions:
            finger = finger_for(fret, position)
            if not 1 <= finger <= 4:
                continue
            if finger in busy:
                continue
            shift = abs(position - state.position)
            out.append(Candidate("", pitch, string, fret, finger, position, shift,
                                 _cost(fret, finger, shift, string, last_string)))

    out.sort(key=lambda c: (c.cost, c.fret))
    return out


def best(pitch: int, state: HandState, gap_beats: float, bpm: float,
         last_string: int | None = None) -> Candidate | None:
    cands = placements(pitch, state, gap_beats, bpm, last_string)
    return cands[0] if cands else None


def menu(pitches: Iterable[int], state: HandState, gap_beats: float, bpm: float,
         last_string: int | None = None, limit: int = 12) -> list[Candidate]:
    """The playable shortlist handed to the model, one option per string."""
    seen: dict[tuple[int, int], Candidate] = {}
    for pitch in sorted(set(pitches)):
        for cand in placements(pitch, state, gap_beats, bpm, last_string):
            key = (cand.pitch, cand.string)
            if key not in seen:
                seen[key] = cand
    ranked = sorted(seen.values(), key=lambda c: (c.cost, c.fret))[:limit]
    return [Candidate(f"c{i + 1}", c.pitch, c.string, c.fret, c.finger,
                      c.position, c.shift, c.cost, c.tags)
            for i, c in enumerate(ranked)]


def state_at(notes: list[Note], t: float) -> HandState:
    """Where the hand is at beat t, given the notes already committed."""
    earlier = sorted((n for n in notes if n.start <= t), key=lambda n: n.start)
    if not earlier:
        return HandState(position=5)
    last = earlier[-1]
    held = tuple(n for n in earlier if n.start < t < n.end)
    return HandState(position=last.position, held=held)


def validate(notes: list[Note], bpm: float) -> list[str]:
    """Check the finished line from scratch, sharing nothing with the generator."""
    problems: list[str] = []
    ordered = sorted(notes, key=lambda n: (n.start, n.string))

    for n in ordered:
        where = f"beat {n.start:g} ({pitch_name(n.pitch)})"
        if not 0 <= n.string <= 3:
            problems.append(f"{where}: string {n.string} does not exist")
            continue
        if not 0 <= n.fret <= MAX_FRET:
            problems.append(f"{where}: fret {n.fret} is off the board")
            continue
        if TUNING[n.string] + n.fret != n.pitch:
            problems.append(f"{where}: {pitch_name(n.pitch)} is not "
                            f"{STRING_NAMES[n.string]}{n.fret}")
        if n.fret == 0:
            if n.finger != 0:
                problems.append(f"{where}: open string marked with finger {n.finger}")
            continue
        if not 1 <= n.position <= MAX_FRET - SPAN:
            problems.append(f"{where}: hand position {n.position} is off the board")
            continue
        if not n.position <= n.fret <= n.position + SPAN:
            problems.append(f"{where}: fret {n.fret} is outside position {n.position}")
        elif n.finger != finger_for(n.fret, n.position):
            problems.append(f"{where}: fret {n.fret} in position {n.position} "
                            f"is finger {finger_for(n.fret, n.position)}, not {n.finger}")
        if not 1 <= n.finger <= 4:
            problems.append(f"{where}: finger {n.finger} does not exist")

    for i, a in enumerate(ordered):
        for b in ordered[i + 1:]:
            if b.start >= a.end:
                break
            if a.finger and a.finger == b.finger and a.string != b.string:
                problems.append(f"beat {b.start:g}: finger {a.finger} is already "
                                f"holding {pitch_name(a.pitch)}")

    for prev, nxt in pairwise(ordered):
        if nxt.fret == 0:
            continue
        ringing = [n for n in ordered
                   if n.start < nxt.start < n.end and n is not nxt]
        if ringing:
            if nxt.position != ringing[0].position:
                problems.append(
                    f"beat {nxt.start:g}: hand moved to {nxt.position} while "
                    f"{pitch_name(ringing[0].pitch)} was still ringing")
            elif nxt.finger in {n.finger for n in ringing}:
                problems.append(
                    f"beat {nxt.start:g}: finger {nxt.finger} is holding "
                    f"{pitch_name(ringing[0].pitch)}")
            continue
        gap_s = max(0.0, nxt.start - prev.end) * 60.0 / bpm
        budget = 0 if gap_s < MIN_SHIFT_GAP_S else max(1, int(gap_s * SHIFT_FRETS_PER_SEC))
        shift = abs(nxt.position - prev.position)
        if shift > budget:
            problems.append(f"beat {nxt.start:g}: hand jumps {shift} frets "
                            f"in {gap_s:.2f}s (budget {budget})")

    return problems
