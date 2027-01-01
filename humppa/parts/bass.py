"""The bass line on the board it is played on: four strings, or five."""
from __future__ import annotations

import random

from humppa import fretboard as fb
from humppa import positions
from humppa.fretboard import BASS, Fretboard, HandState
from humppa.plan import Plan
from humppa.space import Space
from humppa.styles import Style

from .shared import Part, _metre_bass

BASS_PATTERNS = {
    "driving": ((0.0, 2.0, "root"), (1.5, 0.5, "flourish"),
                (2.0, 1.0, "fifth"), (3.5, 0.5, "approach")),
    "sparse": ((0.0, 2.0, "root"), (2.0, 1.8, "fifth")),
    "walking": ((0.0, 1.0, "root"), (1.0, 1.0, "fifth"),
                (2.0, 1.0, "octave"), (3.5, 0.5, "approach")),
}


def bass_part(plan: Plan, chooser, rng: random.Random, space: Space,
              style: Style, board: Fretboard = BASS) -> tuple[Part, list[str]]:
    """The bass line on the board it is played on: four strings, or five."""
    part = Part("Bass", "bass", channel=0, program=33)
    log: list[str] = []
    band = plan.bands["bass"]
    pattern = (BASS_PATTERNS.get(style.slug, BASS_PATTERNS["driving"])
               if abs(plan.bar_len - 4.0) < 1e-9 else _metre_bass(plan))

    def octaves(pc: int) -> list[int]:
        return [p for p in range(band[0], band[1] + 1) if p % 12 == pc]

    def nearest(pitches: list[int], near: int | None) -> int:
        if near is None:
            return pitches[0]
        return min(pitches, key=lambda p: abs(p - near))

    events: list[tuple[float, float, int, int, str]] = []
    flourishes: list[tuple[float, float, int]] = []
    previous_pitch: int | None = None

    for bar in range(plan.bars):
        chord = plan.chords[bar]
        nxt = plan.next_chord(bar)
        bar_start = bar * plan.bar_len
        loud = plan.section_of(bar).energy >= 0.7

        for beat, dur, role in pattern:
            t = bar_start + beat
            here = plan.chord_at(t)      # a busy bar can carry two chords
            if role == "flourish":
                flourishes.append((t, dur, bar))
                continue
            if role == "approach":
                target = nearest(octaves(nxt.root), previous_pitch)
                pitch = nearest([target - 1, target + 1, target - 2, target],
                                previous_pitch)
            elif role == "root":
                pitch = nearest(octaves(here.root), previous_pitch)
            elif role == "fifth":
                fifth_pc = here.pcs[2] if len(here.pcs) >= 3 else (here.root + 7) % 12
                pitch = nearest(octaves(fifth_pc), previous_pitch)
            else:
                fifth_pc = here.pcs[2] if len(here.pcs) >= 3 else (here.root + 7) % 12
                high = [p for p in octaves(here.root) if p <= 40]
                pitch = nearest(high + octaves(fifth_pc), previous_pitch)
            velocity = 96 if beat == 0 else (88 if loud else 84)
            events.append((t, dur, pitch, velocity, role))
            previous_pitch = pitch

    # a bar that changes chord halfway needs the new root under it, or the second
    # chord lives only in the keys and the bass never arrives anywhere
    stated: set[int] = set()
    for index, (t, dur, pitch, velocity, role) in enumerate(events):
        bar = int(t // plan.bar_len)
        if bar in stated or bar >= len(plan.halves) or plan.halves[bar] is None:
            continue
        if role in ("approach", "flourish"):
            continue
        if t - bar * plan.bar_len < plan.bar_len / 2 - 1e-9:
            continue
        half = plan.halves[bar]
        events[index] = (t, dur, nearest(octaves(half.root), pitch), velocity, role)
        stated.add(bar)

    placements = positions.plan([(e[0], e[1], e[2]) for e in events], board, plan.bpm)
    for event, placement in zip(events, placements, strict=False):
        if placement is None:
            log.append(f"bar {int(event[0] // plan.bar_len) + 1} beat "
                       f"{event[0] % plan.bar_len:g}: nothing playable for the "
                       f"{event[4]}, left empty")
            continue
        part.notes.append(placement.note(event[0], event[1], role=event[4],
                                         velocity=event[3]))

    # The flourishes run in time order, so what has started by each one is a
    # growing prefix of the part. Scanning the whole part again for every
    # flourish made the bass quadratic in the length of the arrangement.
    cursor = 0
    started_end = 0.0
    last_note = None
    ringing: list = []
    written: list = []
    for t, dur, bar in flourishes:
        while cursor < len(part.notes) and part.notes[cursor].start <= t:
            note = part.notes[cursor]
            cursor += 1
            last_note = note
            started_end = max(started_end, note.end)
            if note.end > t:
                ringing.append(note)
        ringing = [n for n in ringing if n.end > t]
        # The flourishes already written sit at the end of the part until it is
        # sorted after this loop, so they come after every event note in list
        # order and the cursor never reaches them. They are few, so folding them
        # in here is cheap, and the whole part is not walked again per flourish.
        added = [n for n in written if n.start <= t]
        held = [n for n in ringing if n.start < t]
        held += [n for n in added if n.start < t < n.end]
        held.sort(key=lambda n: n.start)

        latest = last_note
        for n in added:
            if latest is None or n.start >= latest.start:
                latest = n
        end = started_end
        for n in added:
            end = max(end, n.end)
        previous = added[-1] if added else last_note
        chord = plan.chords[bar]
        nxt = plan.next_chord(bar)
        state = HandState(position=latest.position if latest else 5,
                          held=tuple(held))
        gap = t - end if latest is not None else t
        pitches = [p for p in range(band[0], band[1] + 1)
                   if (p % 12) in chord.pcs or (p % 12) == (nxt.root - 1) % 12]
        options = board.menu(pitches, state, max(0.0, gap), plan.bpm,
                             previous.string if previous else None, limit=10)
        if not options:
            continue
        pick = _pick_flourish(chooser, plan, bar, t - bar * plan.bar_len, chord,
                              nxt, state, options, rng, board)
        if pick is None:
            log.append(f"bar {bar + 1} beat {t - bar * plan.bar_len:g}: "
                       f"flourish left as space")
            continue
        cand, why = pick
        note = cand.note(t, dur, role="flourish",
                         source="llm" if why else "code", velocity=84)
        part.notes.append(note)
        written.append(note)
        log.append(f"bar {bar + 1} beat {t - bar * plan.bar_len:g}: flourish "
                   f"{note.label()}{' — ' + why if why else ''}")

    part.notes.sort(key=lambda n: (n.start, n.pitch))
    return part, log


def _pick_flourish(chooser, plan, bar, beat, chord, nxt, state, options, rng,
                   board: Fretboard = BASS):
    menu_lines = [
        f"{cand.cid}: {fb.pitch_name(cand.pitch)} on the "
        f"{board.names[cand.string]} string, fret {cand.fret}, "
        f"finger {cand.finger} ({chord.tone_name(cand.pitch)})"
        for cand in options]
    context = {
        "section": plan.section_of(bar).name, "bar": bar + 1, "beat": beat,
        "chord": chord.name(), "next": nxt.name(), "position": state.position,
        "holding": [f"{fb.pitch_name(n.pitch)} with finger {n.finger}"
                    for n in state.held] or ["nothing"],
        "free": list(state.free_fingers), "options": menu_lines,
    }
    if chooser is not None:
        answer = chooser.pick("flourish", context, [c.cid for c in options] + ["rest"])
        if answer:
            cid, why = answer
            if cid == "rest":
                return None
            for cand in options:
                if cand.cid == cid:
                    return cand, why
            plan.log(f"bar {bar + 1}: model picked {cid}, not on the menu, ignored")
    held_pitch = state.held[0].pitch if state.held else None

    def fallback_score(cand) -> float:
        score = cand.cost
        if chord.tone_name(cand.pitch) == "outside":
            score += 3.0
        if held_pitch is not None:
            if cand.pitch <= held_pitch:
                score += 2.0
            score += 0.3 * abs(cand.pitch - held_pitch - 7)
        return score + rng.random() * 0.4

    return sorted(options, key=fallback_score)[0], ""
