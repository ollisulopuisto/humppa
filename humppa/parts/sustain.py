"""Bowed and blown instruments: held lines and choirs under the sung line."""
from __future__ import annotations

import random

from humppa import voicing
from humppa.fretboard import Note
from humppa.instruments import Instrument
from humppa.plan import Plan
from humppa.space import Space
from humppa.styles import Style

from .shared import Part, _fit_register, _take


def _sung_here(line: list[Note], start: float, dur: float) -> int | None:
    """The line's highest note sounding in this stretch, which harmony sings under."""
    inside = [note.pitch for note in line
              if note.start < start + dur and note.start + note.dur > start]
    return max(inside) if inside else None


def _choir_spans(line: list[Note], bar_start: float, bar_len: float,
                 loud: bool) -> list[tuple[float, float]]:
    """Split a loud bar when the melody launches a fresh second-half phrase."""
    if not loud:
        return [(bar_start, bar_len)]
    candidates = sorted(
        n.start for n in line
        if bar_start + bar_len * 0.375 <= n.start <= bar_start + bar_len - 1.0
        and n.dur >= 0.75
    )
    if not candidates:
        return [(bar_start, bar_len)]
    split = candidates[0]
    return [(bar_start, split - bar_start), (split, bar_start + bar_len - split)]


def sustain_part(plan: Plan, space: Space, instrument: Instrument, role: str,
                 style: Style, rng: random.Random) -> Part:
    part = Part(instrument.name.title(), instrument.slug, channel=5,
                program=instrument.program)
    gap = max(0.25, instrument.min_gap)
    held: list[int] = []
    for bar in range(plan.bars):
        section = plan.section_of(bar)
        chord = plan.chords[bar]
        bar_start = bar * plan.bar_len
        if style.texture == "choir":
            events = _choir_spans(space.line(), bar_start, plan.bar_len,
                                  section.energy >= 0.7)
        else:
            beats = style.pattern if section.energy >= 0.7 else style.pattern[:1]
            events = [(bar_start + beat,
                       plan.bar_len if beat == 0.0 else plan.bar_len / 2)
                      for beat in beats]

        for t, span in events:
            dur = max(instrument.min_dur, min(style.dur, span - gap))
            if dur + gap > span:
                continue
            if style.texture == "single" or role == "melody":
                tones = [p for p in range(instrument.lo, instrument.hi + 1)
                         if p % 12 in chord.pcs]
                pitch = space.choose(tones, t, dur, (instrument.lo + instrument.hi) // 2)
                if pitch is None or space.clash(pitch, t, dur):
                    continue
                part.notes.append(Note(pitch=pitch, start=t, dur=dur,
                                       velocity=instrument.vel(96), role="line"))
                continue
            lead = None
            if style.texture == "choir":
                # the voices stack under the line, and a loud section adds one
                lead = _sung_here(space.line(), t, dur)
                notes = voicing.choir(
                    held, chord, instrument.lo, instrument.hi,
                    4 if section.energy >= 0.7 else 3, lead=lead)
            else:
                notes = voicing.lead(held, chord, instrument.lo, instrument.hi,
                                     4 if section.energy < 0.7 else 3)
            if style.texture != "choir":
                # a choir's register is the line's, not the roomiest one: moving
                # the block an octave up would put the harmony over the singer
                notes = _fit_register(notes, space, t, dur, instrument.lo,
                                      instrument.hi)
            notes = _take(space, notes, t, dur, hi=instrument.hi,
                          lo=instrument.lo,
                          below=lead if style.texture == "choir" else None)
            # keep the voices clear of the sung line: nothing within a tone
            # of it, so the strings swell under or over the tune rather than
            # rubbing against it. This runs after _take, because _take can move
            # a note an octave and land it on top of the line.
            avoid_pitches = [pitch for name, pitch in space.sounding(t, dur)
                             if name in ("line", "source", "bass", "guitar", "keys")]
            if avoid_pitches:
                notes = [p for p in notes
                         if all(abs(p - q) > 2 for q in avoid_pitches)]
            held = notes
            for pitch in notes:
                part.notes.append(Note(pitch=pitch, start=t, dur=dur,
                                       velocity=instrument.vel(80), role="sustain"))
    return part
