"""The drums: kick, snare, hats, cymbals and the fill that turns the loop round."""
from __future__ import annotations

from humppa import pocket
from humppa.drummap import GM as GM_DRUMS
from humppa.drummap import DrumMap
from humppa.fretboard import Note
from humppa.plan import Plan
from humppa.styles import Style

from .shared import EPS, Part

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

# What a style plays when the section is loud: a busier pattern of the same
# family, not the same pattern with the velocity up.
LOUDER = {"rock": "busy", "halftime": "rock"}


def _hat_lean(beat: float) -> int:
    """How far under the beat's own hat this one is played."""
    if abs(beat - round(beat)) < EPS:
        return 0
    return OFFBEAT_HAT if abs(beat * 2 - round(beat * 2)) < EPS else SIXTEENTH_HAT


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
                    if bar_start - 1e-6 <= n.start < bar_start + bar_len - 1e-6)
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
        # last bar of the piece, which leads nowhere unless the piece goes round
        last_bar = (section.fill and bar == section.end_bar - 1) or plan.turns_round(bar)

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
            pulses = [beat for beat in plan.pulses() if beat < plan.bar_len - 1e-6]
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
