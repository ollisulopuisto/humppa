"""Untuned percussion: shaker or tambourine on its own grid."""
from __future__ import annotations

import random

from humppa.fretboard import Note
from humppa.plan import Plan
from humppa.space import Space
from humppa.styles import Style

from .shared import Part

SHAKER, TAMBOURINE = 70, 54


def perc_part(plan: Plan, space: Space, style: Style, rng: random.Random) -> Part:
    part = Part("Percussion", "percussion", channel=4, program=None, drum=True)
    for bar in range(plan.bars):
        section = plan.section_of(bar)
        bar_start = bar * plan.bar_len
        loud = section.energy >= 0.7
        if style.slug == "tambourine":
            for beat in (1.0, 3.0):
                part.notes.append(Note(pitch=TAMBOURINE, start=bar_start + beat,
                                       dur=0.12, velocity=92 if loud else 84))
            continue
        for i in range(int(plan.bar_len / 0.5)):
            beat = i * 0.5
            velocity = (62 if beat % 1 else 74) + (8 if loud else 0)
            part.notes.append(Note(pitch=SHAKER, start=bar_start + beat,
                                   dur=0.12, velocity=velocity))
        for beat in (1.0, 3.0):
            part.notes.append(Note(pitch=TAMBOURINE, start=bar_start + beat,
                                   dur=0.12, velocity=92 if loud else 84))
    return part
