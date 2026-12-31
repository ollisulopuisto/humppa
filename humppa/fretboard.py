"""Fretboards: a bass and a guitar, one finger per fret, four frets under the hand.

Everything the language model is allowed to pick comes out of here, so a picked
note is playable by construction: it already has a string, a fret, a finger and
a hand position the model did not get to invent.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise

SHIFT_FRETS_PER_SEC = 16.0      # how fast the whole hand travels, frets/second
MIN_SHIFT_GAP_S = 0.08          # a move needs this much daylight
_PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def pitch_name(pitch: int) -> str:
    return f"{_PITCH_NAMES[pitch % 12]}{pitch // 12 - 1}"


@dataclass(frozen=True)
class Fretboard:
    tuning: tuple[int, ...]          # lowest string first, MIDI numbers
    names: tuple[str, ...]
    label: str = "bass"
    max_fret: int = 20
    span: int = 3                    # index finger on fret p, pinky on p+3
    shift_rate: float = SHIFT_FRETS_PER_SEC

    def fret(self, pitch: int, string: int) -> int:
        return pitch - self.tuning[string]

    def finger_for(self, fret: int, position: int) -> int:
        return 0 if fret == 0 else fret - position + 1

    def strings(self) -> range:
        return range(len(self.tuning))

    def placements(self, pitch: int, state: HandState, gap_beats: float,
                   bpm: float, last_string: int | None = None) -> list[Candidate]:
        out: list[Candidate] = []
        budget = state.shift_budget(gap_beats, bpm, self.shift_rate)
        busy = set(state.busy)
        taken_strings = {n.string for n in state.held}
        taken_pitches = {n.pitch for n in state.held}
        for string in self.strings():
            if string in taken_strings or pitch in taken_pitches:
                continue          # that string is busy, or the note is already ringing
            fret = self.fret(pitch, string)
            if fret < 0 or fret > self.max_fret:
                continue
            if fret == 0:
                out.append(Candidate("", pitch, string, 0, 0, state.position, 0,
                                     _cost(0, 0, 0, string, last_string), ("open",)))
                continue
            if state.held:
                positions = [state.position]
            else:
                lo = max(1, fret - self.span)
                hi = min(fret, self.max_fret - self.span)
                if lo > hi:
                    continue
                positions = [p for p in range(lo, hi + 1)
                             if abs(p - state.position) <= budget]
                positions.sort(key=lambda p: abs(p - state.position))
                positions = positions[:2]
            for position in positions:
                finger = self.finger_for(fret, position)
                if not 1 <= finger <= 4 or finger in busy:
                    continue
                shift = abs(position - state.position)
                out.append(Candidate("", pitch, string, fret, finger, position, shift,
                                     _cost(fret, finger, shift, string, last_string)))
        out.sort(key=lambda c: (c.cost, c.fret))
        return out

    def best(self, pitch: int, state: HandState, gap_beats: float, bpm: float,
             last_string: int | None = None) -> Candidate | None:
        cands = self.placements(pitch, state, gap_beats, bpm, last_string)
        return cands[0] if cands else None

    def menu(self, pitches: Iterable[int], state: HandState, gap_beats: float,
             bpm: float, last_string: int | None = None,
             limit: int = 12) -> list[Candidate]:
        seen: dict[tuple[int, int], Candidate] = {}
        for pitch in sorted(set(pitches)):
            for cand in self.placements(pitch, state, gap_beats, bpm, last_string):
                seen.setdefault((cand.pitch, cand.string), cand)
        ranked = sorted(seen.values(), key=lambda c: (c.cost, c.fret))[:limit]
        return [Candidate(f"c{i + 1}", c.pitch, c.string, c.fret, c.finger,
                          c.position, c.shift, c.cost, c.tags)
                for i, c in enumerate(ranked)]

    def chord_shape(self, root: int, strings: tuple[int, ...],
                    intervals: tuple[int, ...], state: HandState,
                    gap_beats: float, bpm: float) -> list[Candidate] | None:
        """A stopped chord: same window for every note, barres allowed."""
        best_shape = None
        for start_string in self.strings():
            shape = []
            for offset, interval in enumerate(intervals):
                s = start_string + offset
                if s >= len(self.tuning):
                    shape = []
                    break
                fret = root + interval - self.tuning[s]
                if fret < 0 or fret > self.max_fret:
                    shape = []
                    break
                shape.append((s, fret))
            if not shape:
                continue
            frets = [f for _, f in shape if f > 0]
            if not frets:
                cands = [Candidate("", root + iv, s, 0, 0, state.position, 0, 0.0)
                         for (s, f), iv in zip(shape, intervals, strict=False)]
            else:
                lo, hi = min(frets), max(frets)
                if hi - lo > self.span:
                    continue
                position = lo
                shift = abs(position - state.position)
                if state.held:
                    continue
                budget = state.shift_budget(gap_beats, bpm, self.shift_rate)
                if shift > budget:
                    continue
                cands = []
                for (s, f), iv in zip(shape, intervals, strict=False):
                    finger = 0 if f == 0 else self.finger_for(f, position)
                    cands.append(Candidate("", root + iv, s, f, finger, position,
                                           shift, shift * 2.0))
            cost = cands[0].cost + 0.2 * abs(start_string - 1)
            if best_shape is None or cost < best_shape[0]:
                best_shape = (cost, cands)
        return best_shape[1] if best_shape else None


def _cost(fret: int, finger: int, shift: int, string: int,
          last_string: int | None) -> float:
    cost = 2.0 * shift
    cost += 0.15 * max(0, fret - 7)
    cost += 0.05 * fret
    if last_string is not None and string != last_string:
        cost += 0.25 if abs(string - last_string) == 1 else 0.5
    if finger == 0:
        cost -= 0.10
    return cost


@dataclass(frozen=True)
class Note:
    pitch: int
    start: float
    dur: float
    string: int = -1
    fret: int = -1
    finger: int = -1
    position: int = -1
    role: str = "line"
    source: str = "code"
    velocity: int = 90

    @property
    def end(self) -> float:
        return self.start + self.dur

    def label(self) -> str:
        return f"{pitch_name(self.pitch)} {self.string}:{self.fret} f{self.finger}"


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

    def shift_budget(self, gap_beats: float, bpm: float,
                     rate: float = SHIFT_FRETS_PER_SEC) -> int:
        if self.held:
            return 0
        gap_s = max(0.0, gap_beats) * 60.0 / bpm
        if gap_s < MIN_SHIFT_GAP_S:
            return 0
        return max(1, int(gap_s * rate))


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

    def note(self, start: float, dur: float, role: str = "line",
             source: str = "code", velocity: int = 90) -> Note:
        return Note(pitch=self.pitch, start=start, dur=dur, string=self.string,
                    fret=self.fret, finger=self.finger, position=self.position,
                    role=role, source=source, velocity=velocity)

    def label(self) -> str:
        return f"{pitch_name(self.pitch)} {self.string}:{self.fret} f{self.finger}"


def state_at(notes: list[Note], t: float) -> HandState:
    earlier = sorted((n for n in notes if n.start <= t), key=lambda n: n.start)
    if not earlier:
        return HandState(position=5)
    held = tuple(n for n in earlier if n.start < t < n.end)
    return HandState(position=earlier[-1].position, held=held)


def validate(board: Fretboard, notes: list[Note], bpm: float) -> list[str]:
    """Check a finished part from scratch. Shares nothing with the generator."""
    problems: list[str] = []
    ordered = sorted(notes, key=lambda n: (n.start, n.string))

    for n in ordered:
        where = f"beat {n.start:g} ({pitch_name(n.pitch)})"
        if not 0 <= n.string < len(board.tuning):
            problems.append(f"{where}: string {n.string} does not exist on the {board.label}")
            continue
        if not 0 <= n.fret <= board.max_fret:
            problems.append(f"{where}: fret {n.fret} is off the board")
            continue
        if board.tuning[n.string] + n.fret != n.pitch:
            problems.append(f"{where}: {pitch_name(n.pitch)} is not "
                            f"{board.names[n.string]}{n.fret}")
        if n.fret == 0:
            if n.finger != 0:
                problems.append(f"{where}: open string marked with finger {n.finger}")
            continue
        if not 1 <= n.position <= board.max_fret - board.span:
            problems.append(f"{where}: hand position {n.position} is off the board")
            continue
        if not n.position <= n.fret <= n.position + board.span:
            problems.append(f"{where}: fret {n.fret} is outside position {n.position}")
        elif n.finger != board.finger_for(n.fret, n.position):
            problems.append(f"{where}: fret {n.fret} in position {n.position} is "
                            f"finger {board.finger_for(n.fret, n.position)}, not {n.finger}")
        if not 1 <= n.finger <= 4:
            problems.append(f"{where}: finger {n.finger} does not exist")

    # a finger can hold a barre (one fret, several strings) but not two frets
    # by index: slicing the tail copies the rest of the part once per note
    for i, a in enumerate(ordered):
        for j in range(i + 1, len(ordered)):
            b = ordered[j]
            if b.start >= a.end:
                break
            # a missing string is already reported above and has no name
            if a.string == b.string and 0 <= a.string < len(board.tuning):
                problems.append(f"beat {b.start:g}: two notes on the "
                                f"{board.names[a.string]} string at once")
            if a.finger and a.finger == b.finger and a.fret != b.fret:
                problems.append(f"beat {b.start:g}: finger {a.finger} is holding "
                                f"fret {a.fret} and cannot also stop fret {b.fret}")

    # What is still sounding, kept up to date as the pairs advance: rebuilding
    # it from the whole part for every pair made this check quadratic.
    active: list[Note] = []
    cursor = 0
    for prev, nxt in pairwise(ordered):
        while cursor < len(ordered) and ordered[cursor].start < nxt.start:
            active.append(ordered[cursor])
            cursor += 1
        active = [n for n in active if n.end > nxt.start]
        if nxt.fret == 0:
            continue
        ringing = [n for n in active if n is not nxt]
        if ringing:
            if nxt.position != ringing[0].position:
                problems.append(f"beat {nxt.start:g}: hand moved to {nxt.position} "
                                f"while {pitch_name(ringing[0].pitch)} was ringing")
            elif nxt.finger in {n.finger for n in ringing} and nxt.fret != ringing[0].fret:
                problems.append(f"beat {nxt.start:g}: finger {nxt.finger} is holding "
                                f"{pitch_name(ringing[0].pitch)}")
            continue
        gap_s = max(0.0, nxt.start - prev.end) * 60.0 / bpm
        budget = 0 if gap_s < MIN_SHIFT_GAP_S else max(1, int(gap_s * board.shift_rate))
        shift = abs(nxt.position - prev.position)
        if shift > budget:
            problems.append(f"beat {nxt.start:g}: hand jumps {shift} frets in "
                            f"{gap_s:.2f}s (budget {budget})")

    return problems


BASS = Fretboard((28, 33, 38, 43), ("E", "A", "D", "G"), "bass", 20, 3)
GUITAR = Fretboard((40, 45, 50, 55, 59, 64), ("E", "A", "D", "G", "B", "e"), "guitar",
                   20, 3, shift_rate=22.0)
# a five string bass is a four string with a low B under it; everything above
# the B is the same instrument, so the fingering rules are the same rules
BASS5 = Fretboard((23, 28, 33, 38, 43), ("B", "E", "A", "D", "G"), "five-string bass",
                  20, 3)
# the upright is tuned like the bass guitar and played nothing like it: no
# frets, a hand that moves slower, and the neck ends where the hand does.
# Thumb position above that is a different technique, not a longer board.
DOUBLE_BASS = Fretboard((28, 33, 38, 43), ("E", "A", "D", "G"), "double bass",
                        12, 5)
CELLO = Fretboard((36, 43, 50, 57), ("C", "G", "D", "A"), "cello",
                  16, 3, shift_rate=14.0)
# the section's upper two are the same bowed machinery on their own necks: the
# viola a fifth above the cello's top string, the violin a fourth above that.
VIOLA = Fretboard((48, 55, 62, 69), ("C", "G", "D", "A"), "viola",
                  16, 3, shift_rate=14.0)
VIOLIN = Fretboard((55, 62, 69, 76), ("G", "D", "A", "E"), "violin",
                   16, 3, shift_rate=14.0)
