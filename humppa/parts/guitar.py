"""The guitar: single lines, arpeggios or block chords on its own board."""
from __future__ import annotations

import random

from humppa.fretboard import GUITAR, HandState
from humppa.instruments import Instrument
from humppa.plan import Plan
from humppa.space import Space
from humppa.styles import Style

from .shared import Part, _metre_beats, _voicing, pick_placement, root_pitch


def guitar_part(plan: Plan, space: Space, instrument: Instrument, style: Style,
                rng: random.Random) -> Part:
    part = Part("Guitar", "guitar", channel=1, program=30)
    board = instrument.board or GUITAR
    lo_band, hi_band = plan.bands["guitar"]
    top = max(lo_band, hi_band - 12)
    position = 5                     # a fret, not a pitch: the hand starts near the nut

    for bar in range(plan.bars):
        section = plan.section_of(bar)
        chord = plan.chords[bar]
        bar_start = bar * plan.bar_len
        loud = section.energy >= 0.7
        low = lo_band if not loud else min(lo_band + 12, top)
        high = min(lo_band + 7, top) if not loud else top
        root = root_pitch(chord.root, low, high)
        beats = _metre_beats(plan, style.pattern)
        pushed: set[float] = set()
        if loud and style.texture == "block" and style.slug == "heavy":
            # the push: a loud section doubles the attacks, a sixteenth before
            # each beat rather than on the off-beat. The keys stab the off-beats
            # in a loud section, and two parts playing a short note at the same
            # moment mask each other, so the guitar leans in instead of landing
            # where the keys already are. A single-note line does not push: one
            # note at a time has no room to lean into the next.
            # never the downbeat: its push lands in the bar before, and on the
            # last bar of the piece that is a chop after the music has stopped
            pushed = {round((beat - 0.25) % plan.bar_len, 3) for beat in beats
                      if beat >= 0.25}
            beats = tuple(sorted(set(beats) | pushed))

        for index, beat in enumerate(beats):
            t = bar_start + beat
            gap = t - (part.notes[-1].end if part.notes else 0.0)
            state = HandState(position=position)
            dur = style.dur if style.texture != "hold" else max(style.dur, 3.5)
            if beat in pushed:
                # a push is a short lean into the beat, not a second chord. The
                # guitar's own floor is 0.25, so the note ends exactly on the
                # beat it leans into and the two do not overlap
                dur = min(dur, 0.25)

            if style.texture == "single":
                tones = [root, root + 7, root + 12]
                pitch = space.choose([p for p in tones if p <= hi_band], t, dur, root)
                if pitch is None:
                    continue
                placed = pick_placement(board, state, gap, plan.bpm, [pitch])
                if placed is None:
                    continue
                part.notes.append(placed.note(t, dur, role="line",
                                              velocity=100 if loud else 86))
                position = placed.position
                continue

            if style.texture == "arp":
                tones = [p for p in _voicing(chord, root, hi_band, root) if p >= lo_band]
                if not tones:
                    continue
                pitch = tones[index % len(tones)]
                pitch = space.choose([pitch, pitch + 12], t, dur, root) or pitch
                if space.clash(pitch, t, dur):
                    pitch = space.choose([pitch + 12, pitch - 12], t, dur, root) or pitch
                if space.clash(pitch, t, dur):
                    continue
                placed = None
                for candidate in (pitch, pitch + 12, pitch - 12):
                    if not lo_band <= candidate <= hi_band:
                        continue
                    placed = pick_placement(board, state, gap, plan.bpm, [candidate])
                    if placed is not None:
                        break
                if placed is None:
                    continue
                part.notes.append(placed.note(t, dur, role="arp", velocity=92))
                position = placed.position
                continue

            if space.clash(root, t, dur, floor=lo_band) and root - 12 >= lo_band:
                root -= 12
            shape = board.chord_shape(root, (0, 1, 2), (0, 7, 12), state, gap, plan.bpm)
            if not shape:
                continue
            kept = []
            for cand in shape:
                if kept and space.clash(cand.pitch, t, dur, floor=lo_band):
                    continue
                kept.append(cand)
            for cand in kept:
                part.notes.append(cand.note(t, dur,
                                            role="power" if style.texture == "block" else "chord",
                                            velocity=100 if loud else 74))
            position = shape[0].position
    return part
