"""The players. Each one writes inside the plan, the style and the shared space."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from . import fretboard as fb
from . import instruments as instrumentsmod
from . import playability, pocket, positions, voicing

# Drums are written as roles and the map decides the note, so the same part
# plays into a GM kit or into a rack whose pads are somewhere else entirely.
from .drummap import GM as GM_DRUMS
from .drummap import DrumMap
from .fretboard import BASS, GUITAR, HandState, Note
from .harmony import Chord
from .instruments import Instrument
from .plan import Plan
from .space import Space
from .styles import Style

EPS = 1e-6
SHAKER, TAMBOURINE = 70, 54


@dataclass
class Part:
    name: str
    instrument: str
    notes: list[Note] = field(default_factory=list)
    channel: int = 0
    program: int | None = None
    drum: bool = False


def _metre_beats(plan: Plan, beats: tuple[float, ...]) -> tuple[float, ...]:
    """The places a part attacks in a bar of this metre.

    Four-four is the metre every pattern here was written in, so it is used as
    written. Any other metre is played on its own pulses, because a pattern is a
    set of places inside a bar and a bar of three beats has no beat 3.5.
    """
    if abs(plan.bar_len - 4.0) < 1e-9:
        return beats
    return tuple(beat for beat in plan.pulses() if beat < plan.bar_len - 1e-9)


def _metre_bass(plan: Plan) -> tuple[tuple[float, float, str], ...]:
    """A bassline for a bar that is not four beats: root, then fifth."""
    pulses = [beat for beat in plan.pulses() if beat < plan.bar_len - 1e-9]
    if not pulses:
        return ()
    events = [(pulses[0], max(0.5, (pulses[1] if len(pulses) > 1 else plan.bar_len) - 0.25),
               "root")]
    if len(pulses) > 1:
        events.append((pulses[1], max(0.5, plan.bar_len - pulses[1] - 0.25), "fifth"))
    if len(pulses) > 2:
        events.append((pulses[-1], 0.5, "approach"))
    return tuple(events)


def root_pitch(pc: int, lo: int, hi: int, near: int | None = None) -> int:
    options = [p for p in range(lo, hi + 1) if p % 12 == pc]
    if not options:
        return lo
    if near is None:
        return options[0]
    return min(options, key=lambda p: abs(p - near))


def _voicing(chord: Chord, lo: int, hi: int, near: int | None = None,
             sevenths: bool = False) -> list[int]:
    root = root_pitch(chord.root, lo, hi, near)
    notes = [root]
    for pc in chord.pcs[1:]:
        for pitch in (root + ((pc - chord.root) % 12),
                      root + ((pc - chord.root) % 12) + 12):
            if pitch <= hi:
                notes.append(pitch)
                break
    if sevenths and len(chord.pcs) > 3:
        seventh = root + ((chord.pcs[3] - chord.root) % 12) + 12
        if seventh <= hi:
            notes.append(seventh)
    return sorted(set(notes))


def pick_placement(board, state, gap, bpm, pitches, last_string=None, prefer_pos=None):
    cands = []
    for pitch in pitches:
        cands.extend(board.placements(pitch, state, gap, bpm, last_string))
    if not cands:
        return None
    if prefer_pos is not None:
        exact = [c for c in cands if c.position == prefer_pos]
        if exact:
            cands = exact
    return min(cands, key=lambda c: (c.cost, c.pitch))


def _fit_register(notes: list[int], space: Space, start: float, dur: float,
                  lo: int, hi: int) -> list[int]:
    """Move a whole voicing an octave to the register with the most room."""
    if not notes:
        return notes
    best = None
    for shift in (0, -12, 12, -24, 24):
        moved = [p + shift for p in notes]
        if min(moved) < lo or max(moved) > hi:
            continue
        clearance = min(space.gaps(moved, start, dur))
        score = (clearance, -abs(shift))
        if best is None or score > best[0]:
            best = (score, moved)
    return best[1] if best else notes


def _take(space: Space, notes: list[int], start: float, dur: float,
          centre: int | None = None, need: int = 2, hi: int = 96, lo: int = 0,
          below: int | None = None) -> list[int]:
    """Keep the notes of a voicing that are not sitting on top of someone else.

    A voice that collides is moved an octave, and `below` is the ceiling it may
    not cross: a choir moves down, because moving up would put it over the line
    it is singing under.
    """
    kept = []
    for pitch, gap in zip(notes, space.gaps(notes, start, dur), strict=False):
        if gap < 1:
            if below is None:
                moved = pitch + 12
                if moved <= hi and space.gaps([moved], start, dur)[0] >= 1:
                    kept.append(moved)
                continue
            for candidate in (pitch - 12, pitch + 12):
                if not lo <= candidate <= hi or candidate >= below:
                    continue
                if space.gaps([candidate], start, dur)[0] >= 1:
                    kept.append(candidate)
                    break
            continue
        kept.append(pitch)
    if not kept:
        chosen = space.choose(notes, start, dur, centre, need)
        return [chosen] if chosen is not None else []
    return sorted(set(kept))


# ---------------------------------------------------------------- bass

BASS_PATTERNS = {
    "driving": ((0.0, 2.0, "root"), (1.5, 0.5, "flourish"),
                (2.0, 1.0, "fifth"), (3.5, 0.5, "approach")),
    "sparse": ((0.0, 2.0, "root"), (2.0, 1.8, "fifth")),
    "walking": ((0.0, 1.0, "root"), (1.0, 1.0, "fifth"),
                (2.0, 1.0, "octave"), (3.5, 0.5, "approach")),
}


def bass_part(plan: Plan, chooser, rng: random.Random, space: Space,
              style: Style, board: fb.Fretboard = BASS) -> tuple[Part, list[str]]:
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
        nxt = plan.chords[bar + 1] if bar + 1 < plan.bars else chord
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
        nxt = plan.chords[bar + 1] if bar + 1 < plan.bars else chord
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
                   board: fb.Fretboard = BASS):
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


# ---------------------------------------------------------------- guitar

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


# ---------------------------------------------------------------- keys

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


# ---------------------------------------------------------------- melody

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


# ---------------------------------------------------------------- percussion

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


# ---------------------------------------------------------------- bowed and blown

def _sung_here(line: list[Note], start: float, dur: float) -> int | None:
    """The line's highest note sounding in this stretch, which harmony sings under."""
    inside = [note.pitch for note in line
              if note.start < start + dur and note.start + note.dur > start]
    return max(inside) if inside else None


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
        beats = style.pattern if section.energy >= 0.7 else style.pattern[:1]

        for _index, beat in enumerate(beats):
            t = bar_start + beat
            span = plan.bar_len if beat == 0.0 else plan.bar_len / 2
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
            held = notes
            for pitch in notes:
                part.notes.append(Note(pitch=pitch, start=t, dur=dur,
                                       velocity=instrument.vel(80), role="sustain"))
    return part


# ---------------------------------------------------------------- drums

DRUM_PATTERNS = {
    "rock": {"hats": (0.5,), "kick": (0.0, 2.0), "snare": (1.0, 3.0)},
    "halftime": {"hats": (0.5,), "kick": (0.0,), "snare": (2.0,)},
    "busy": {"hats": (0.25,), "kick": (0.0, 1.5, 2.0), "snare": (1.0, 3.0)},
}

# A hand on a hat leans on the beat and lets the notes between fall away; level
# hats are what makes programmed drums sound programmed.
OFFBEAT_HAT, SIXTEENTH_HAT = 12, 24
# Snare taps around the backbeat, felt more than heard.
GHOST_BEATS, GHOST_VELOCITY = (1.75, 2.25), 34


def _hat_lean(beat: float) -> int:
    """How far under the beat's own hat this one is played."""
    if abs(beat - round(beat)) < EPS:
        return 0
    return OFFBEAT_HAT if abs(beat * 2 - round(beat * 2)) < EPS else SIXTEENTH_HAT


# What a style plays when the section is loud: a busier pattern of the same
# family, not the same pattern with the velocity up.
LOUDER = {"rock": "busy", "halftime": "rock"}


def _follow_the_bass(plan: Plan, bar: int, bar_start: float, bar_len: float,
                     kick_beats: list[float], bass: list[Note], hot: bool,
                     fill_bar: bool) -> tuple[list[float], set[float]]:
    """Put the kick on the bass, and the answers where the bass is not.

    A kick on every downbeat of the bar is a grid. The kick drum and the bass
    are the pair a listener feels, so the kick follows the bass line: it lands
    on the bass notes that fall on a beat, and it answers in the first gap the
    bass leaves, once per bar, and only when the section is loud enough to
    carry an answer.
    """
    if not bass:
        return list(kick_beats), set()      # no bass is not a bass full of gaps
    onsets = sorted(n.start - bar_start for n in bass
                    if bar_start - EPS <= n.start < bar_start + bar_len - EPS)
    out = list(kick_beats)
    followed = 0
    for onset in onsets:
        if abs(onset - round(onset)) > pocket.SAME_MOMENT:
            continue                  # an off-beat bass note is answered, not doubled
        if any(abs(onset - beat) < pocket.SAME_MOMENT for beat in out):
            continue                  # the pattern already has this one
        if fill_bar and onset >= 3.0:
            continue                  # the fill owns the last beat of a section
        out.append(onset)
        followed += 1
    answer: float | None = None
    if hot and not fill_bar:
        for slot in (1.5, 2.5):
            if slot >= bar_len:
                continue
            if any(abs(slot - beat) < pocket.SAME_MOMENT for beat in out):
                continue
            if any(abs(slot - onset) <= pocket.FLAM for onset in onsets):
                continue              # the bass is there, so it is not a gap
            answer = slot
            break
    if answer is not None:
        out.append(answer)
    if followed or answer is not None:
        said = []
        if followed:
            said.append(f"kick on {followed} of the bass's own beats")
        if answer is not None:
            said.append(f"answer in the gap at beat {bar_start + answer:g}")
        plan.decide("groove", f"the kick, bar {bar + 1}", ", ".join(said),
                    "the kick follows the bass line, not the bar grid")
    return out, ({answer} if answer is not None else set())


# A line this high is already in the cymbal's register: a crash on top of it
# masks the melody, and an open hat rings on into it.
HIGH_LINE = 72


def _line_is_high(line: list[Note] | None) -> bool:
    if not line:
        return False
    pitches = sorted(note.pitch for note in line)
    return pitches[int(0.8 * (len(pitches) - 1))] >= HIGH_LINE


def drums_part(plan: Plan, style: Style, drum_map: DrumMap = GM_DRUMS,
               bass: list[Note] | None = None,
               line: list[Note] | None = None) -> Part:
    part = Part("Drums", "drums", channel=9, program=None, drum=True)
    kick, snare = drum_map.note_for("kick"), drum_map.note_for("snare")
    hat, ohat = drum_map.note_for("hat"), drum_map.note_for("open_hat")
    crash = drum_map.note_for("crash")
    ride = drum_map.note_for("ride")
    high = _line_is_high(line)
    cymbal = ride if high else crash
    fill_pitches = [drum_map.note_for(role) for role in
                    ("snare", "high_tom", "mid_tom", "floor_tom")]
    pattern = DRUM_PATTERNS.get(style.slug, DRUM_PATTERNS["rock"])
    for bar in range(plan.bars):
        section = plan.section_of(bar)
        bar_start = bar * plan.bar_len
        hot = section.energy >= 0.7
        if hot and style.slug in LOUDER:
            # a loud section is a different pattern, not the same one hit harder
            pattern = DRUM_PATTERNS[LOUDER[style.slug]]
            plan.decide("contrast", f"the drums, bar {bar + 1}",
                        f"{LOUDER[style.slug]} pattern",
                        "the section is loud, so the kit changes pattern rather "
                        "than playing its own louder")
        else:
            pattern = DRUM_PATTERNS.get(style.slug, DRUM_PATTERNS["rock"])
        step = pattern["hats"][0]
        # a fill belongs on the bar that leads into the next phrase, not on the
        # last bar of the piece, which leads nowhere
        last_bar = section.fill and bar == section.end_bar - 1

        for i in range(int(plan.bar_len / step)):
            beat = i * step
            open_here = hot and not high and abs(beat - 3.5) < 1e-6
            pitch = ohat if open_here else hat
            part.notes.append(Note(pitch=pitch, start=bar_start + beat, dur=0.2,
                                   velocity=(86 if hot else 70)
                                   - (_hat_lean(beat) if pitch == hat else 0)))
        if abs(plan.bar_len - 4.0) < 1e-9:
            kicks, snares = pattern["kick"], pattern["snare"]
        else:
            # a metre is its pulses: the kick marks the first and the last of
            # them, the snare answers on the one after the first
            pulses = [beat for beat in plan.pulses() if beat < plan.bar_len - 1e-9]
            kicks = tuple(dict.fromkeys([pulses[0], pulses[-1]])) if pulses else ()
            snares = (pulses[1],) if len(pulses) > 2 else (
                (pulses[-1],) if len(pulses) > 1 else ())
        kick_beats = list(kicks) + ([3.5] if hot and style.slug == "rock" else [])
        answers: set[float] = set()
        if bass is not None:
            kick_beats, answers = _follow_the_bass(plan, bar, bar_start, plan.bar_len,
                                                   kick_beats, bass, hot, last_bar)
        for beat in kick_beats:
            part.notes.append(Note(pitch=kick, start=bar_start + beat, dur=0.25,
                                   velocity=92 if beat in answers else 104))
        if abs(plan.bar_len - 4.0) < 1e-9:
            fill_beats = tuple(3.0 + i * 0.25 for i in range(4)) if last_bar else ()
        else:
            last_pulse = plan.pulses()[-1]
            fill_beats = tuple(beat for beat in (last_pulse + i * 0.25 for i in range(4))
                               if beat < plan.bar_len - 1e-9) if last_bar else ()
        for beat in snares:
            if any(abs(beat - fill) < 1e-6 for fill in fill_beats):
                continue      # the fill takes the backbeat, it does not double it
            part.notes.append(Note(pitch=snare, start=bar_start + beat, dur=0.25,
                                   velocity=100 if hot else 88))
        # the end of a section belongs to its fill, or to the ending
        if hot and bar != section.end_bar - 1 and abs(plan.bar_len - 4.0) < 1e-9:
            part.notes.extend(Note(pitch=snare, start=bar_start + beat, dur=0.1,
                                   velocity=GHOST_VELOCITY) for beat in GHOST_BEATS)
        if bar == section.start_bar and hot:
            part.notes.append(Note(pitch=cymbal, start=bar_start, dur=1.0,
                                   velocity=84 if high else 96))
        if last_bar:
            for i, beat in enumerate(fill_beats):
                pitch = fill_pitches[i]
                part.notes.append(Note(pitch=pitch, start=bar_start + beat,
                                       dur=0.2, velocity=96 - i * 4))
    if line is not None and any(note.pitch == cymbal for note in part.notes):
        plan.decide("cymbal", "the cymbals",
                    "ride" if high else "crash",
                    ("the line sits at or above the cymbal's register, so a crash "
                     "would mask it" if high else
                     "the line sits below the cymbals, so the crash has room"))
    return part
