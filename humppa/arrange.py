"""One line in, one part out. Shared by the command line and the Ableton script."""
from __future__ import annotations

import math
import random

from . import collisions, drummap, feel, harmony, instruments, physics, positions, slides
from . import decisions as decisionsmod
from . import explore as exploremod
from . import fretboard as fb
from . import parts as partsmod
from . import section as sectionmod
from .harmony import PC_NAMES, Chord
from .instruments import Instrument
from .plan import Plan, Section, build_sections
from .space import Space
from .styles import style_for

BAND_KEY = {"bass": "bass", "rhythm": "guitar", "harmony": "keys",
            "melody": "line", "drums": "drums"}


# The device arranges one role per button press, and every press rebuilt the
# same plan: key detection, chord search, section form, reasons, and second
# chords over the whole line, five times for five parts. All of those depend
# only on the line and the settings, so the latest template is kept and a fresh
# Plan (with fresh mutable lists and Section copies) is rebuilt around it. Only
# one entry is held, because only the line being arranged is ever asked for
# twice.
_PLAN_CACHE: dict[tuple, tuple] = {}


def _line_signature(line: list[fb.Note]) -> tuple:
    # velocity is included because build_sections (form.build_form) weights bar
    # activity by note.velocity.
    return tuple((n.pitch, round(n.start, 4), round(n.dur, 4), n.velocity)
                 for n in line)


LOUD = 0.7        # the energy a section has to reach to carry a second chord


def make_plan(line: list[fb.Note], bpm: float, bar_len: float, bars: int,
              tonic: int | None = None, mode: str | None = None,
              metre: tuple[int, int] | None = None, scale=None,
              explore: str | None = None, radiohead: bool = False) -> Plan:
    signature = (bpm, bar_len, bars, tonic, mode, metre, scale, explore,
                 radiohead, _line_signature(line))
    cached = _PLAN_CACHE.get(signature)
    if cached is None:
        confidence = None
        if scale is not None:
            # the set said what it is in, so the key is not something to guess
            tonic, mode = scale.root, scale.mode
        elif tonic is None or mode is None:
            tonic, mode, confidence = harmony.detect_key(_raw(line))
        pool = None
        explored = None
        if explore:
            pool, explored = exploremod._pool_for_level(tonic, mode, explore)
        if radiohead and scale is None:
            pool = harmony.merge_pools(pool or [], harmony.radiohead_pool(tonic, mode))
        candidates = harmony.harmonise(_raw(line), tonic, mode, bars, bar_len,
                                      scale=scale, pool=pool,
                                      explored=explored, explore_level=explore)
        chords = [candidates[bar][0][0] for bar in range(bars)]
        built = Plan(bpm=bpm, bar_len=bar_len, bars=bars, tonic=tonic, mode=mode,
                     sections=build_sections(bars, line, bar_len),
                     chords=list(chords), signature=metre)
        record_reasons(built, line, chords, candidates, confidence, bar_len, scale)
        add_second_chords(built, line, scale)
        _PLAN_CACHE.clear()
        cached = (tonic, mode, tuple(built.chords), tuple(built.sections),
                  tuple(built.halves), tuple(built.decisions))
        _PLAN_CACHE[signature] = cached
    tonic, mode, chords, sections, halves, decisions = cached
    return Plan(
        bpm=bpm, bar_len=bar_len, bars=bars, tonic=tonic, mode=mode,
        sections=[Section(s.name, s.start_bar, s.bars, s.energy, s.driver,
                          s.why, s.driver_why, s.state, s.fill)
                  for s in sections],
        chords=list(chords),
        decisions=list(decisions),
        halves=list(halves),
        signature=metre,
    )


def add_second_chords(plan: Plan, line, scale=None) -> None:
    """Give the second half of a loud bar its own chord, where the next bar moves.

    One chord a bar is a grid. A busy bar that is going somewhere gets the
    dominant of where it is going in its second half, so the next bar lands
    rather than arrives. A quiet bar keeps its one chord: there is no room for a
    second one when nothing else is moving.
    """
    plan.halves = [None] * plan.bars
    raw = _raw(line)
    by_bar = _by_bar(raw, plan.bars, plan.bar_len)
    for bar in range(plan.bars - 1):
        if plan.section_of(bar).energy < LOUD:
            continue
        got = harmony.second_chord(plan.chords[bar], plan.chords[bar + 1], scale)
        if got is None:
            continue
        chord, why = got
        # the chord has to serve the melody that is actually playing there: a
        # preparation that fights the line is not an arrival, it is a mistake
        start = bar * plan.bar_len + plan.bar_len / 2
        half = [n for n in by_bar[bar] if n.start >= start - 1e-6]
        if any((note.pitch - chord.root) % 12 in (1, 2) for note in half):
            # a melody note a step over the new root sits in the same register
            # as the root the bass is about to play: the ear hears a fight, not
            # an arrival, and no voicing rescues it
            continue
        if any(harmony.rubs(chord, note.pitch) for note in half):
            held = harmony.suspended(chord, scale)
            if held is None or any(harmony.rubs(held, note.pitch) for note in half):
                continue
            why = (f"{chord.name()} would put a tone a semitone from the tune, so its "
                   f"third is suspended and the pull to {plan.chords[bar + 1].name()} stays")
            chord = held
        plan.halves[bar] = chord
        plan.decide("chord", f"bar {bar + 1}, second half", chord.name(), why)


def record_reasons(plan: Plan, line, chords: list[Chord], candidates, confidence,
                   bar_len: float, scale=None) -> None:
    """Record what the plan decided and why, on every path that builds one.

    The command line records its own, because it may have asked a model; this is
    the rules-only path the device and the band take, and it has to explain
    itself just as well, or the device arranges silently.
    """
    if scale is not None:
        plan.decide("key", "the arrangement",
                    f"{PC_NAMES[plan.tonic]} {plan.mode}",
                    f"the set is in {scale.name or 'a scale of its own'}, "
                    f"so the chords are the scale's")
        plan.log(harmony.scale_pool(scale)[1])
    elif confidence is None:
        plan.decide("key", "the arrangement",
                    f"{PC_NAMES[plan.tonic]} {plan.mode}",
                    "it was given rather than detected")
    else:
        plan.decide("key", "the arrangement",
                    f"{PC_NAMES[plan.tonic]} {plan.mode}",
                    f"the line's notes weigh toward it (confidence {confidence:.2f})")
    for section in plan.sections:
        plan.decide("section", decisionsmod.section_label(section),
                    f"{section.bars} bars at energy {section.energy:.2f}",
                    section.why)
    raw = _raw(line)
    by_bar = _by_bar(raw, plan.bars, bar_len)
    for bar in range(plan.bars):
        start = bar * bar_len
        inside = by_bar[bar]
        previous = chords[bar - 1] if bar else None
        mine = harmony.explain_chord(chords[bar], raw, start, bar_len, previous, inside)
        theirs = None
        if len(candidates[bar]) > 1:
            runner = candidates[bar][1][0]
            if runner.root != chords[bar].root:
                theirs = harmony.explain_chord(runner, raw, start, bar_len,
                                               previous, inside)
        plan.decide("chord", f"bar {bar + 1}", chords[bar].name(),
                    mine.describe(theirs))


def _by_bar(raw, bars: int, bar_len: float):
    """The line's notes filed by the bar they sound in.

    Both passes over the plan ask for one bar's notes, and walking the whole
    line for each bar made the work grow with bars times notes.
    """
    out = [[] for _ in range(bars)]
    for note in raw:
        index = int(note.start / bar_len)
        for bar in (index - 1, index, index + 1):
            if not 0 <= bar < bars:
                continue
            start = bar * bar_len
            if start - 1e-6 <= note.start < start + bar_len - 1e-6:
                out[bar].append(note)
    return out


def _raw(notes: list[fb.Note]):
    from .smf import RawNote
    return [RawNote(n.pitch, n.start, n.dur, n.velocity) for n in notes]


def arrange_for_role(line: list[fb.Note], bpm: float, bar_len: float, bars: int,
                     role: str, instrument: Instrument,
                     existing: list[fb.Note] | None = None,
                     tonic: int | None = None, mode: str | None = None,
                     seed: int = 7, style: str | None = None,
                     swing: float = 0.0, humanise: float = 0.12,
                     drum_map=None, metre: tuple[int, int] | None = None,
                     scale=None, feel_sections: bool = False, loops: bool = False,
                     explore: str | None = None, bass_slides: bool = False
                     ) -> tuple[Plan, partsmod.Part, list[str], list, object]:
    """Build the plan and the requested part. Rules only, no model."""
    plan = make_plan(line, bpm, bar_len, bars, tonic, mode, metre, scale,
                     explore=explore)
    plan.loops = loops
    key = BAND_KEY.get(role, "keys")
    plan.bands[key] = (instrument.lo, instrument.hi)
    rng = random.Random(seed)
    chosen_style = style_for(instrument.slug, style)
    space = Space()
    if existing:
        space.add("source", existing)
    else:
        space.add("source", line)
    plan.decide("style", f"the {instrument.slug}", chosen_style.name,
                chosen_style.note)

    # the section's own three voices are the strings' way of harmonising; a style
    # that asks for a choir (Queen) sings the block instead
    sectioned = (instrument.slug == "strings" and role == "harmony"
                 and chosen_style.texture != "choir")
    section_problems: list[str] = []

    if sectioned:
        # a string section is three players, each with its own bow and board, so
        # it is written and finished voice by voice rather than as one part
        part, section_problems = _string_section(plan, space, chosen_style, bpm)
    elif instrument.model == "drums":
        # the drums are written against the bass, and the device arranges one
        # role per button press: the bass is written here too, rules only, so
        # the drums button and the band button write the same part
        bass_space = Space()
        bass_space.add("source", line)
        bass_part, _ = partsmod.bass_part(plan, None, random.Random(seed), bass_space,
                                          style_for("electric-bass", None))
        bass_part.notes = finish_part(bass_part.notes,
                                      instruments.INSTRUMENTS["electric-bass"],
                                      bass_space, plan, "bass", bpm)
        part = partsmod.drums_part(plan, chosen_style, drum_map or drummap.GM,
                                   bass=bass_part.notes, line=line)
    elif instrument.model == "percussion":
        part = partsmod.perc_part(plan, space, chosen_style, rng)
    elif instrument.model == "fretboard":
        if role == "bass":
            part, _ = partsmod.bass_part(plan, None, rng, space, chosen_style,
                                         board=instrument.board or fb.BASS)
        else:
            part = partsmod.guitar_part(plan, space, instrument, chosen_style, rng)
    elif instrument.model in ("bowed", "brass"):
        part = partsmod.sustain_part(plan, space, instrument, role, chosen_style, rng)
    elif role == "melody":                  # keyboard, the tune
        part = partsmod.melody_part(plan, space, (instrument.lo, instrument.hi),
                                    rng, chosen_style)
    else:                                   # keyboard, comping
        part = partsmod.keys_part(plan, space, instrument, chosen_style, rng)

    if instrument.board is not None and instrument.model != "fretboard":
        # a bowed instrument with a board is played with fingers on strings
        # too: the notes it was written are placed on the neck before anything
        # checks them, exactly as a bass line is
        part.notes = _place_on_board(part.notes, instrument.board, bpm)
    if instrument.model not in ("drums", "percussion") and not sectioned:
        # a drum kit has no pitch to fold and no register to avoid: its part is
        # written hit by hit and the band path does not touch it either. Physics
        # still checks it below, and a kit that cannot be played says so.
        part.notes = physics.apply(part.notes, instrument, bpm)
        part.notes = _avoid(part.notes, space, instrument,
                            allow_move=instrument.board is None, band=plan.bands[key],
                            plan=plan, part=key,
                            under_line=chosen_style.texture == "choir")
        part.notes = physics.apply(part.notes, instrument, bpm)
        part.notes = _avoid(part.notes, space, instrument, allow_move=False,
                            band=plan.bands[key], plan=plan, part=key)
    part.name, part.program = instrument.name.title(), instrument.program
    problems = section_problems if sectioned else physics.check(part.notes, instrument,
                                                               bpm)
    if instrument.board is not None:
        problems += fb.validate(instrument.board, part.notes, bpm)
    if instrument.slug == "acoustic-guitar":
        # a strum is an articulation, not a different part: the checks above run
        # on the grid, then each string of the chord lands a hair after the last
        part.notes = _strum(part.notes)

    bundle = {("drums" if instrument.model in ("drums", "percussion") else key):
              part.notes, "line": line}
    if existing:
        plan.bands["existing"] = (min(n.pitch for n in existing),
                                  max(n.pitch for n in existing))
        bundle["existing"] = existing
    findings = collisions.check(plan, bundle)
    # feel last: the checks above describe the grid, this is how it is played.
    # The drums are left alone: a drummer's dynamics are already written into
    # the part, hit by hit, and a velocity curve over them flattens the accents
    # the writing put there. The band path leaves them alone for the same
    # reason, and the two have to agree.
    if instrument.model not in ("drums", "percussion"):
        if feel_sections:
            part.notes = feel.by_section(part.notes, plan, amount=humanise,
                                         swing=swing, seed=seed)
        else:
            part.notes = feel.humanise(part.notes, amount=humanise, swing=swing,
                                       seed=seed, bar_len=plan.bar_len)
    # pocket: the offset is a style parameter, applied after the checks, the
    # same way the band path and the file path apply it
    part.notes = feel.offset(part.notes, chosen_style.microtiming)
    part.notes = trim_to_piece(part.notes, plan.bars * plan.bar_len)
    if bass_slides and role == "bass" and instrument.board is not None:
        # an overlap on purpose, so after every pass that would trim it
        part.notes = slides.add(part.notes, instrument.board, bpm)
    return plan, part, problems, findings, chosen_style


def _breath_for_shifts(notes: list[fb.Note], board, member, bpm: float) -> list[fb.Note]:
    """Release a bowed note early enough for the hand to make the next shift."""
    ordered = sorted(notes, key=lambda n: (n.start, n.string))
    for i in range(len(ordered) - 1):
        prev, nxt = ordered[i], ordered[i + 1]
        if nxt.fret == 0 or nxt.start <= prev.start:
            continue
        shift = abs(nxt.position - prev.position)
        if shift == 0:
            continue
        need_s = max(fb.MIN_SHIFT_GAP_S, shift / board.shift_rate) + 1e-3
        need_beats = need_s * bpm / 60.0
        allowed_dur = nxt.start - prev.start - need_beats
        if prev.end > nxt.start - need_beats and allowed_dur >= member.min_dur:
            ordered[i] = fb.Note(
                pitch=prev.pitch, start=prev.start, dur=allowed_dur,
                string=prev.string, fret=prev.fret, finger=prev.finger,
                position=prev.position, velocity=prev.velocity,
                role=prev.role, source=prev.source,
            )
    return ordered


def _string_section(plan: Plan, space: Space, style, bpm: float,
                    band_key: str = "keys"):
    """Write the three voices, place each on its own board, and check it there.

    Each voice goes through the same finishing a single part does, in order, and
    is added to the space before the next one is placed: that is what makes the
    viola sit above the cello and the violin above the viola instead of on them.
    """
    # the section reaches the cello's C2 even though the pad it replaces does
    # not: the band the clash check uses is the section's own, not the
    # instrument's, so a melody-role pad is written exactly as it was before
    plan.bands[band_key] = (sectionmod.MEMBERS["cello"].lo,
                            sectionmod.MEMBERS["violin"].hi)
    written = sectionmod.write(plan, space, style, _line_of(space))
    problems: list[str] = []
    merged: list[fb.Note] = []
    for name in sectionmod.VOICES:
        member = sectionmod.MEMBERS[name]
        notes = _place_on_board(written[name], member.board, bpm)
        notes = physics.apply(notes, member, bpm)
        notes = _avoid(notes, space, member, allow_move=False,
                       band=(member.lo, member.hi), plan=plan, part=name)
        notes = physics.apply(notes, member, bpm)
        notes = _breath_for_shifts(notes, member.board, member, bpm)
        problems += physics.check(notes, member, bpm)
        problems += fb.validate(member.board, notes, bpm)
        space.add(name, notes)
        merged.extend(notes)
    merged.sort(key=lambda note: (note.start, note.pitch))
    part = partsmod.Part("String section", "strings", channel=5,
                         program=instruments.INSTRUMENTS["strings"].program,
                         notes=merged)
    return part, problems


def _line_of(space: Space) -> list[fb.Note]:
    """The sung line as the space holds it, whichever name the path gave it."""
    return space.line()


def _place_on_board(notes: list[fb.Note], board, bpm: float) -> list[fb.Note]:
    """Give every note a string, a fret and a finger on this board."""
    events = [(n.start, n.dur, n.pitch, n.velocity, n.role) for n in notes]
    placements = positions.plan([(e[0], e[1], e[2]) for e in events], board, bpm)
    placed = {id(event): place for event, place in zip(events, placements, strict=False)}
    out = []
    for note, event in zip(notes, events, strict=False):
        place = placed[id(event)]
        if place is None:
            # the planner refuses a note the hand cannot reach from where it
            # is, and the first note has no "before" to move from: a player
            # puts the hand down where the phrase starts, so the fallback does
            # the same and takes the nearest fret that carries the pitch
            options = [(abs(note.pitch - board.tuning[string] - 5), string)
                       for string in board.strings()
                       if 0 <= note.pitch - board.tuning[string] <= board.max_fret]
            if not options:
                out.append(note)      # outside the board entirely; the check says so
                continue
            _cost, string = min(options)
            fret = note.pitch - board.tuning[string]
            position = max(1, fret - 1)
            out.append(fb.Note(pitch=note.pitch, start=note.start, dur=note.dur,
                               string=string, fret=fret,
                               finger=board.finger_for(fret, position),
                               position=position, velocity=note.velocity,
                               role=note.role, source=note.source))
            continue
        out.append(place.note(note.start, note.dur, role=note.role,
                              velocity=note.velocity))
    return out


def finish_part(notes: list[fb.Note], instrument: Instrument, space, plan, role: str,
                bpm: float) -> list[fb.Note]:
    """The two passes every finished part goes through, in one place.

    The band and the device have to write the same part, and they only do that
    if they finish it the same way: physics, the avoid pass, physics again and
    the avoid pass that may not move anything. Having it in one function is the
    difference between the two paths agreeing by construction and agreeing on
    the demo by luck.
    """
    band = plan.bands.get(role, (instrument.lo, instrument.hi))
    notes = physics.apply(notes, instrument, bpm)
    notes = _avoid(notes, space, instrument, allow_move=instrument.board is None,
                   band=band, plan=plan, part=role)
    notes = physics.apply(notes, instrument, bpm)
    return _avoid(notes, space, instrument, allow_move=False, band=band,
                  plan=plan, part=role)


def trim_to_piece(notes: list[fb.Note], limit: float) -> list[fb.Note]:
    """Nothing starts after the piece ends, and nothing rings past it.

    Feel moves notes by a few milliseconds after the checks, and a bar shorter
    than the pattern it holds can leave a note a hair over the last bar line.
    Both are the same defect: a note the piece has no room for.
    """
    out = []
    for original in notes:
        room = limit - original.start
        if room < 1e-3:
            # a note with less than a millisecond of the piece left has none
            continue
        note = original
        if note.dur > room:
            note = fb.Note(pitch=note.pitch, start=note.start, dur=room,
                           string=note.string, fret=note.fret,
                           finger=note.finger, position=note.position,
                           velocity=note.velocity, role=note.role,
                           source=note.source)
        out.append(note)
    return out


def _avoid(notes: list[fb.Note], space, instrument, allow_move: bool = True,
           band: tuple[int, int] | None = None,
           plan=None, part: str = "", under_line: bool = False) -> list[fb.Note]:
    """Last pass: nothing sits a semitone from a part that is already sounding.

    Physics can fold a chord after the writer checked it, so this runs on the
    finished notes and moves or drops whatever ended up on top of someone.
    """
    lo, hi = band if band else (instrument.lo, instrument.hi)
    # a choir sings under the line, so its voices may only move down: lifting one
    # an octave would put it over the singer, which is the thing being avoided
    line = space.line() if under_line else []
    out = []
    moved_count = 0
    dropped_count = 0
    for note in notes:
        if space.gaps([note.pitch], note.start, note.dur)[0] >= 1:
            out.append(note)
            continue
        ceiling = None
        if line:
            sounding = [other.pitch for other in line
                        if other.start < note.start + note.dur
                        and other.start + other.dur > note.start]
            ceiling = max(sounding) if sounding else None
        moved = None
        for shift in ((-12, 12) if under_line else ((12, -12) if allow_move else ())):
            candidate = note.pitch + shift
            if ceiling is not None and candidate >= ceiling:
                continue
            if (lo <= candidate <= hi
                    and space.gaps([candidate], note.start, note.dur)[0] >= 1):
                moved = candidate
                break
        if moved is None:
            dropped_count += 1
            continue
        moved_count += 1
        out.append(fb.Note(pitch=moved, start=note.start, dur=note.dur,
                           string=-1, fret=-1, finger=-1, position=-1,
                           velocity=note.velocity, role=note.role,
                           source=note.source))
    if plan is not None and (moved_count or dropped_count):
        # The moves are the same decision made once per note: keep the count
        # and the reason, not a row per note, or the plan sheet becomes a log.
        where = f"the {part}" if part else "the part"
        what = []
        if moved_count:
            what.append(f"{moved_count} note(s) moved an octave")
        if dropped_count:
            what.append(f"{dropped_count} dropped")
        if moved_count and dropped_count:
            why = ("each one landed on a pitch another part was already sounding; "
                   "the moved ones found a free octave and the dropped ones did not"
                   if allow_move else
                   "each one landed on a pitch another part was already sounding "
                   "and moving was disabled")
        elif moved_count:
            why = ("each one landed on a pitch another part was already sounding, "
                   "and the octave beside it was free")
        elif not allow_move:
            why = ("each one landed on a pitch another part was already sounding "
                   "and moving was disabled")
        else:
            why = ("each one landed on a pitch another part was already sounding "
                   "and neither octave beside it was free")
        plan.decide("space", where, ", ".join(what), why)
    return out


def _strum(notes: list[fb.Note]) -> list[fb.Note]:
    """An acoustic chord is rolled, not struck flat: each string a hair later."""
    out = sorted(notes, key=lambda n: (n.start, n.pitch))
    grouped: dict[float, list[fb.Note]] = {}
    for note in notes:
        grouped.setdefault(round(note.start, 6), []).append(note)
    out = []
    for start in sorted(grouped):
        for index, note in enumerate(sorted(grouped[start], key=lambda n: n.pitch)):
            out.append(fb.Note(pitch=note.pitch, start=note.start + index * 0.03,
                               dur=max(0.05, note.dur - index * 0.03),
                               string=note.string, fret=note.fret,
                               finger=note.finger, position=note.position,
                               velocity=note.velocity, role=note.role,
                               source=note.source))
    return out


def melody_of(notes: list[fb.Note]) -> list[fb.Note]:
    """One line from a polyphonic clip: the top note of each onset."""
    ordered = sorted(notes, key=lambda n: (round(n.start, 4), -n.pitch))
    line: list[fb.Note] = []
    for note in ordered:
        if line and abs(line[-1].start - note.start) < 1e-4:
            continue
        line.append(note)
    line.sort(key=lambda n: n.start)
    out = []
    for index, note in enumerate(line):
        nxt = line[index + 1].start if index + 1 < len(line) else note.end
        dur = min(note.dur, max(0.05, nxt - note.start))
        out.append(fb.Note(pitch=note.pitch, start=note.start, dur=dur,
                           velocity=note.velocity))
    return out


def bars_for(length: float, bar_len: float = 4.0) -> int:
    return max(1, math.ceil(length / bar_len - 1e-6))
