"""The melody: a counter-melody inside the chord, one note at a time."""
from __future__ import annotations

import random

from humppa.fretboard import Note
from humppa.plan import Plan
from humppa.space import Space
from humppa.styles import Style

from .shared import Part


def melody_part(plan: Plan, space: Space, band: tuple[int, int],
                rng: random.Random, style: Style) -> Part:
    part = Part("Melody", "melody", channel=3, program=81)
    lo, hi = band
    prev = None
    for bar in range(plan.bars):
        chord = plan.chords[bar]
        bar_start = bar * plan.bar_len
        for beat in (0.5, 1.5, 2.5, 3.5):
            t = bar_start + beat
            tones = [p for p in range(lo, hi + 1) if p % 12 in chord.pcs]
            if not tones:
                continue
            pitch = space.choose(tones, t, 0.45, prev or (lo + hi) // 2, need=2)
            if pitch is None or space.clash(pitch, t, 0.45):
                continue
            part.notes.append(Note(pitch=pitch, start=t, dur=0.45, velocity=84,
                                   role="counter"))
            prev = pitch
    return part
