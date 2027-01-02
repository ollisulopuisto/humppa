"""Find the line's hook: the bar that comes back, rhythm and contour.

A hook is what a listener remembers, and the plainest rule for finding one is
repetition. Two bars are the same hook when their notes start on the same
sixteenths and move by the same intervals from the first note, so a repeat in
another key still counts. How long each note is held is not compared: nobody
lets go of a note at the same moment twice. The bar that repeats most often is
the hook; a tie goes to the earliest bar, the first one a listener heard.

`rhythm_fit` is what a writer quotes it with: the hook's rhythm, squeezed into
a gap the line leaves open. Nothing in the band calls either of them yet.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .fretboard import Note

STEPS_PER_BEAT = 4       # the grid bars are compared and quoted on: sixteenths
LEAST = 2                # one note is an event, not a figure


@dataclass(frozen=True)
class Hook:
    bar: int
    notes: tuple[tuple[float, float, int], ...]   # onset in the bar, dur, interval
    occurrences: tuple[int, ...]

    @property
    def rhythm(self) -> tuple[tuple[float, float], ...]:
        return tuple((onset, dur) for onset, dur, _interval in self.notes)


def _step(beats: float) -> int:
    """The nearest sixteenth, halves always up so every bar rounds alike."""
    return math.floor(beats * STEPS_PER_BEAT + 0.5 + 1e-6)


def _bar_notes(line: list[Note], bars: int, bar_len: float) -> list[list[Note]]:
    """The notes of each bar, a downbeat played early filed where it was meant."""
    out: list[list[Note]] = [[] for _ in range(bars)]
    for note in line:
        bar = math.floor(_step(note.start) / STEPS_PER_BEAT / bar_len + 1e-6)
        if 0 <= bar < bars:
            out[bar].append(note)
    for notes in out:
        notes.sort(key=lambda n: (_step(n.start), n.pitch))
    return out


def _signature(notes: list[Note], bar_start: float) -> tuple[tuple[int, int], ...]:
    first = notes[0].pitch
    return tuple((_step(note.start - bar_start), note.pitch - first) for note in notes)


def find_hook(line: list[Note], bars: int, bar_len: float) -> Hook | None:
    """The most repeated bar of the line, or the densest if none repeats."""
    if bars <= 0 or bar_len <= 0:
        return None
    by_bar = _bar_notes(line, bars, bar_len)
    groups: dict[tuple, list[int]] = {}
    for bar, notes in enumerate(by_bar):
        if len(notes) >= LEAST:
            groups.setdefault(_signature(notes, bar * bar_len), []).append(bar)
    if not groups:
        return None

    repeated = [found for found in groups.values() if len(found) > 1]
    if repeated:
        found = max(repeated, key=lambda bars_: (len(bars_), -bars_[0]))
    else:
        found = max(groups.values(), key=lambda bars_: (len(by_bar[bars_[0]]), -bars_[0]))
    bar = found[0]
    first = by_bar[bar][0].pitch
    notes = tuple((max(0.0, round(note.start - bar * bar_len, 3)), round(note.dur, 3),
                   note.pitch - first) for note in by_bar[bar])
    return Hook(bar=bar, notes=notes, occurrences=tuple(found))


def rhythm_fit(hook: Hook, gap_len: float) -> list[tuple[float, float]]:
    """The hook's rhythm as (start, dur) inside a gap, or nothing if it will not go.

    Starts are measured from the hook's first note, so a hook that opens with a
    rest still answers at the top of the gap. It is squeezed to fit, never
    stretched. Notes the squeeze puts on one sixteenth become one note, and no
    note rings into the next: this is a rhythm for one voice.
    """
    room = math.floor(gap_len * STEPS_PER_BEAT + 1e-6)
    if room < LEAST or len(hook.notes) < LEAST:
        return []
    opening = min(onset for onset, _dur in hook.rhythm)
    span = max(onset + dur for onset, dur in hook.rhythm) - opening
    scale = min(1.0, room / STEPS_PER_BEAT / span) if span > 0 else 1.0
    lengths: dict[int, int] = {}
    for onset, dur in hook.rhythm:
        start = _step((onset - opening) * scale)
        if start < room:
            lengths[start] = max(lengths.get(start, 1), _step(dur * scale))
    if len(lengths) < LEAST:
        return []
    starts = sorted(lengths)
    return [(start / STEPS_PER_BEAT,
             min(lengths[start], following - start) / STEPS_PER_BEAT)
            for start, following in zip(starts, [*starts[1:], room], strict=True)]
