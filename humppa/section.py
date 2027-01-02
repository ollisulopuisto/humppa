"""The string section: a violin and a viola on the cello's bowed machinery.

A section is not a patch that plays a chord. The strings on A Design for Life
are two held lines swelling over the band with the cello moving underneath them,
and the three of them sit outside the sung line's register rather than on top of
it. The cello is already an instrument; the violin and the viola are the same
bowed machinery on their own boards, and this writes all three against each
other.

The order is the band's order: the lowest voice goes first, because it is the
one the others are placed above. `write` returns the three raw lines and puts
nothing in the shared space itself: each voice is written against the ones
already written and against the sung line, and the caller places the finished
notes on their boards and adds them to the space one at a time. No voice is
allowed within three semitones of the sung line it is playing under.

The swell is the arrangement's, not a plugin's: the section's dynamic grows
across the quiet bars and arrives at the lift, which is where the violin enters.
A held note cannot crescendo inside itself in plain MIDI, so the swell is
written bow by bow, which is how a section actually swells.
"""
from __future__ import annotations

from . import fretboard as fb
from .instruments import SECTION, Instrument
from .plan import Plan
from .space import Space
from .styles import Style

# Bottom up, and written in this order: the cello is the line the others sit on.
VOICES = ("cello", "viola", "violin")
MEMBERS: dict[str, Instrument] = SECTION

LOUD = 0.7        # the energy a section needs before the violin comes in
CLEAR = 3         # semitones kept between a voice and the sung line
CELLO_TOP = 52    # the cello stays under the viola, not level with it
QUIET_VELOCITY = 55
LOUD_VELOCITY = 95


def write(plan: Plan, space: Space, style: Style,
          line: list[fb.Note]) -> dict[str, list[fb.Note]]:
    """All three voices, written against each other and against the sung line."""
    voices: dict[str, list[fb.Note]] = {}
    for name in VOICES:
        voices[name] = voice(plan, space, style, name, line, voices)
    _say_what_it_did(plan, voices)
    return voices


def voice(plan: Plan, space: Space, style: Style, name: str,
          line: list[fb.Note],
          below: dict[str, list[fb.Note]] | None = None) -> list[fb.Note]:
    """One player's line: long bows, in its own register, clear of the melody."""
    member = MEMBERS[name]
    notes: list[fb.Note] = []
    previous: int | None = None
    rested = 0
    for bar in range(plan.bars):
        if name == "violin" and not _lifted(plan, bar):
            continue                      # it comes in where the arrangement does
        bar_start = bar * plan.bar_len
        sung = _sung_band(line, bar_start, plan.bar_len)
        beats = [beat for beat in style.pattern if beat < plan.bar_len - 1e-9]
        for index, beat in enumerate(beats):
            start = bar_start + beat
            span = (beats[index + 1] if index + 1 < len(beats) else plan.bar_len) - beat
            # Leave enough bow-change/shift breathing room on tighter metres (e.g. 3/4)
            # without shortening 4/4 pad (3.5) or swell (1.6) bows.
            shift_gap = max(member.min_gap, min(0.35, span * 0.25))
            dur = max(member.min_dur, min(style.dur, span - shift_gap))
            lo, hi = _window(name, below or {}, start, dur, member, sung)
            pitch = _pick(plan.chord_at(start), lo, hi, previous,
                          _prefers(name, index), space, start, dur)
            if pitch is None:
                rested += 1
                continue
            notes.append(fb.Note(pitch=pitch, start=start, dur=dur,
                                 velocity=_velocity(member, plan, bar),
                                 role="section"))
            previous = pitch
    if rested:
        plan.decide("strings", f"the {name}",
                    f"rests at {rested} of the {name}'s bows",
                    "the sung line leaves it no room outside its own register")
    return notes


def _prefers(name: str, index: int) -> tuple[int, ...]:
    """Which chord tone this voice wants: the cello states, the others colour."""
    if name == "cello":
        return (0,) if index == 0 else (7, 3)
    return (3, 7)


def _lifted(plan: Plan, bar: int) -> bool:
    """Has the arrangement lifted by this bar? Once it has, the section is in."""
    return any(section.start_bar <= bar and section.energy >= LOUD
               for section in plan.sections)


def _sung_band(line: list[fb.Note], start: float, dur: float) -> tuple[int, int] | None:
    sung = [n.pitch for n in line if n.start < start + dur and start < n.end]
    if not sung:
        return None
    return min(sung), max(sung)


def _window(name: str, below: dict[str, list[fb.Note]], start: float, dur: float,
            member: Instrument,
            sung: tuple[int, int] | None) -> tuple[int, int]:
    """Where this voice may sing: its own range, minus the singer's, above the rest."""
    lo, hi = member.lo, member.hi
    if name == "cello":
        hi = min(hi, CELLO_TOP)
    if sung is not None:
        low, high = sung
        if name == "violin":
            lo = max(lo, high + CLEAR)     # over the line, never through it
        else:
            hi = min(hi, low - CLEAR)      # under it
    lower = [note.pitch for other in VOICES[:VOICES.index(name)]
             for note in below.get(other, ())
             if note.start < start + dur and start < note.end]
    if lower:
        lo = max(lo, max(lower) + CLEAR)   # the stack, not a cluster
    return lo, hi


def _pick(chord, lo: int, hi: int, previous: int | None, prefers: tuple[int, ...],
          space: Space, start: float, dur: float) -> int | None:
    options = [p for p in range(lo, hi + 1) if p % 12 in chord.pcs]
    if not options:
        return None
    sounding = space.sounding(start, dur)
    if any(other == "bass" and p < 45 for other, p in sounding):
        # Match collisions.py's mud rule: don't attack below A2 alongside bass.
        above_mud = [p for p in options if p >= 45]
        if above_mud:
            options = above_mud
    band_pitches = [p for other, p in sounding
                    if other in ("line", "source", "bass", "guitar", "keys")]
    if band_pitches:
        options = [p for p in options if all(abs(p - q) > 2 for q in band_pitches)]
    if not options:
        return None
    free = [p for p in options if space.gaps([p], start, dur)[0] >= 1]
    options = free or options

    def rank(pitch: int) -> tuple:
        degree = (pitch - chord.root) % 12
        wanted = 0 if degree in prefers else 1
        near = abs(pitch - previous) if previous is not None else 0
        return (wanted, near, pitch)

    return min(options, key=rank)


def _level(plan: Plan, bar: int) -> float:
    """How loud the section is in this bar, between its own energy and the lift."""
    section = plan.section_of(bar)
    index = plan.sections.index(section)
    peak = max(other.energy for other in plan.sections[index:])
    floor = min(other.energy for other in plan.sections)
    if section.bars <= 1:
        raw = section.energy
    else:
        here = (bar - section.start_bar) / (section.bars - 1)
        raw = section.energy + (peak - section.energy) * here
    if floor < LOUD and peak > floor:
        return max(0.0, min(1.0, (raw - floor) / (peak - floor)))
    return raw


def _velocity(member: Instrument, plan: Plan, bar: int) -> int:
    level = _level(plan, bar)
    return member.vel(round(QUIET_VELOCITY + level * (LOUD_VELOCITY - QUIET_VELOCITY)))


def _say_what_it_did(plan: Plan, voices: dict[str, list[fb.Note]]) -> None:
    lift = next((bar for bar in range(plan.bars) if _lifted(plan, bar)), None)
    if voices["violin"] and lift is not None:
        plan.decide("strings", "the violin", f"enters at bar {lift + 1}",
                    "the arrangement lifts there, and a section that is in stays in")
    held = voices["viola"] or voices["cello"]
    if held:
        soft = min(n.velocity for n in held)
        loud = max(n.velocity for n in held)
        if loud > soft:
            plan.decide("strings", "the swell", f"{soft} to {loud}",
                        "the section grows across the quiet bars and arrives at the lift")
    if voices["cello"]:
        plan.decide("strings", "the cello", "root on the first bow, then the fifth",
                    "the cello is the bottom of the section and moves under the held chords")
