"""The line that answers another line.

A bassline is half a song. It owns the bottom, and when nothing else is playing
the top of the arrangement is empty: a band built around a bassline with no tune
sounds like a backing track waiting for somebody. The counter is the simplest
thing that fixes it, and it follows the rule the drums already follow: it speaks
where the line has stopped.

Nothing here is a model and nothing here guesses. The line is read as phrases,
a phrase ends where the line rests for a beat, and the answer goes into the
first rest of each bar.
"""
from __future__ import annotations

from itertools import pairwise

from . import fretboard as fb
from . import pocket
from .parts import Part
from .plan import Plan
from .space import Space

COUNTER_FLOOR = 55      # G3: a line that sits below this is the bass, not a tune
PHRASE_REST = 1.0       # a rest this long ends a phrase, and the answer goes in it
ANSWER_AFTER = 0.5      # the answer starts half a beat into the rest
ANSWER_DUR = 0.45
ANSWER_STEP = 0.5       # the second note of the answer follows the first by this
TOP_MARGIN = 3          # the counter starts this far above the line's highest note
TOP_SPAN = 16           # and stays within this of its own bottom
TOP_LIMIT = 100


def is_bass_line(line: list[fb.Note]) -> bool:
    """Is this line the bottom of the song rather than its tune?

    Register is the only honest signal available: a line whose notes mostly sit
    below G3 is played as a bass, and whatever plays it, the top is free.
    """
    if not line:
        return False
    pitches = sorted(note.pitch for note in line)
    return pitches[len(pitches) // 2] < COUNTER_FLOOR


def _rests(line: list[fb.Note], start: float, end: float) -> list[tuple[float, float]]:
    """Where the line is silent between these two beats, as (start, length)."""
    edges = {start, end}
    for note in line:
        edges.add(min(max(note.start, start), end))
        edges.add(min(max(note.start + note.dur, start), end))
    out = []
    for left, right in pairwise(sorted(edges)):
        if right - left <= pocket.FLAM:
            continue
        if any(note.start < right and left < note.start + note.dur for note in line):
            continue
        out.append((left, right - left))
    return out


def write(plan: Plan, space: Space, line: list[fb.Note]) -> Part:
    """Write the answer to `line` into the gaps it leaves."""
    part = Part("Counter", "lead", channel=5, program=81)
    if not is_bass_line(line):
        # a tune is already the top line, whether or not it rests: the counter
        # is for a line that owns the bottom and leaves the top empty
        return part
    bottom = max(note.pitch for note in line) + TOP_MARGIN
    top = min(bottom + TOP_SPAN, TOP_LIMIT)
    centre = (bottom + top) // 2
    for bar in range(plan.bars):
        bar_start = bar * plan.bar_len
        rest = next((left + ANSWER_AFTER
                     for left, length in _rests(line, bar_start, bar_start + plan.bar_len)
                     if length >= PHRASE_REST), None)
        if rest is None:
            continue
        tones = [pitch for pitch in range(bottom, top + 1)
                 if pitch % 12 in plan.chords[bar].pcs]
        if not tones:
            continue
        first = space.choose(tones, rest, ANSWER_DUR, centre, need=2)
        if first is None or space.clash(first, rest, ANSWER_DUR, floor=bottom):
            continue
        loud = plan.section_of(bar).energy >= 0.7
        part.notes.append(fb.Note(pitch=first, start=rest, dur=ANSWER_DUR,
                                  velocity=84 if loud else 74, role="counter"))
        higher = [pitch for pitch in tones if pitch > first]
        second = min(higher) if higher else None
        later = rest + ANSWER_STEP
        if second is not None and later + ANSWER_DUR <= bar_start + plan.bar_len \
                and not space.clash(second, later, ANSWER_DUR, floor=bottom):
            part.notes.append(fb.Note(pitch=second, start=later, dur=ANSWER_DUR,
                                      velocity=84 if loud else 74, role="counter"))
        plan.decide("counter", f"the counter, bar {bar + 1}",
                    f"answers the line in the gap at beat {rest:g}",
                    "the line leaves a gap of a whole beat there, and a band "
                    "with a bassline and nothing on top is a backing track")
    if part.notes:
        # the band only knows a register for a part that has something in it
        plan.bands["lead"] = (bottom, top)
    return part
