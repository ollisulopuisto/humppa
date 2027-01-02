"""The keys: pads, stabs, broken chords or a choir stacked under the line."""
from __future__ import annotations

import random

from humppa import instruments as instrumentsmod
from humppa import playability, voicing
from humppa.fretboard import Note
from humppa.harmony import Chord
from humppa.instruments import Instrument
from humppa.plan import Plan
from humppa.space import Space
from humppa.styles import Style

from .shared import Part, _fit_register, _metre_beats, _take

TOP_VOICE_LEAN = 10


def keys_part(plan: Plan, space: Space, instrument: Instrument, style: Style,
              rng: random.Random) -> Part:
    part = Part("Keys", "keys", channel=2, program=instrument.program)
    klo, khi = plan.bands["keys"]
    prev: list[int] = []
    for bar in range(plan.bars):
        section = plan.section_of(bar)
        bar_start = bar * plan.bar_len
        loud = section.energy >= 0.7 and style.loud_pattern is not None
        pattern, note_dur = style.pattern, style.dur
        if loud:
            # the pa of an oom-pah: under a driving band the keys answer between
            # the beats instead of holding a chord through them
            pattern, note_dur = style.loud_pattern, style.loud_dur or style.dur
        beats = _metre_beats(plan, (pattern if section.energy >= 0.7
                                    else pattern[:max(1, len(pattern) // 2)]))
        for index, beat in enumerate(beats):
            t = bar_start + beat
            # a held pad is what the quiet bars get. A loud pattern is played
            # short whatever the texture says, or the organ would hold through
            # the chorus it is supposed to be rocking
            dur = (note_dur if loud or style.texture != "hold"
                   else max(style.dur, plan.bar_len - 0.2))
            voices = 4 if section.energy < 0.7 else 3
            notes = voicing.lead(prev, plan.chord_at(t), klo, khi, voices)
            notes = _fit_register(notes, space, t, dur, klo, khi)
            folded = playability.fold_into_span(notes)
            if folded != notes:
                # the voice leading found a good chord and a hand that cannot
                # reach it; the top note comes down an octave, which keeps the
                # chord and the player
                plan.decide("voicing", f"the {part.name.lower()}, bar {bar + 1}",
                            f"{len(notes)} notes folded into one hand",
                            "the voicing the voices wanted was wider than a hand "
                            "span, so its top note came down an octave")
                notes = folded
            if style.texture == "arp":
                notes = [notes[index % len(notes)]] if notes else []
            # the registration is pulled before the clash check, so a doubled
            # octave or fifth that lands on the singer is dropped like any other
            notes = _registered(notes, plan.chord_at(t), instrument, khi,
                                space, t, dur)
            notes = _take(space, notes, t, dur, (klo + khi) // 2, hi=khi)
            sung = [p for name, p in space.sounding(t, dur) if name in ("line", "source")]
            if sung:
                notes = [p for p in notes if all(abs(p - q) > 2 for q in sung)]
            if not notes:
                continue
            level = 84 if section.energy >= 0.7 else 70
            for pitch in notes:
                # the top of a chord is the tune a listener follows, so the
                # inner voices sit back and leave it room
                inner = TOP_VOICE_LEAN if pitch != max(notes) else 0
                part.notes.append(Note(pitch=pitch, start=t, dur=dur,
                                       velocity=instrument.vel(level - inner),
                                       role="comp" if style.texture != "hold" else "pad"))
            prev = notes
    pulled = _pulled(instrument)
    if pulled is not None:
        plan.decide("registration", f"the {part.name.lower()}", pulled.name,
                    pulled.note or "the drawbar set the part is written for")
    return part


def _pulled(instrument: Instrument):
    """The drawbar set this instrument is pulled out to, if it has drawbars."""
    if not instrument.drawbars:
        return None
    return instrumentsmod.REGISTRATIONS.get(instrument.registration)


def _registered(notes: list[int], chord: Chord, instrument: Instrument,
                hi: int, space: Space, start: float, dur: float) -> list[int]:
    """What the chord sounds like through this registration.

    The voice leading writes the chord; the drawbars decide how much of it is
    heard. A full registration pulls the octave coupler and the fifth, which is
    what makes a rock organ big without a fader to push.
    """
    pulled = _pulled(instrument)
    if pulled is None or not notes:
        return notes
    out = sorted(set(notes))
    if pulled.octave and out[-1] + 12 <= hi:
        out.append(out[-1] + 12)
    if pulled.fifth:
        fifth = (chord.root + 7) % 12
        above = [pitch for pitch in range(out[-1], hi + 1) if pitch % 12 == fifth]
        if above:
            out.append(above[0])
    # a registration pushes notes into registers the voice leading never chose,
    # so the ones that land on the singer are dropped here: the arrangement
    # check would only complain about them afterwards
    sung = [pitch for name, pitch in space.sounding(start, dur)
            if name in ("line", "source")]
    kept = [pitch for pitch in out
            if not any(pitch >= 55 and abs(pitch - voice) <= 2 for voice in sung)]
    return sorted(set(kept))
