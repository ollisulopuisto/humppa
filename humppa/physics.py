"""What the instrument will and will not do, applied and then checked.

`apply` fixes a written part so it obeys the instrument. `check` verifies a
finished part from scratch, and shares nothing with the writer or with apply.
"""
from __future__ import annotations

from itertools import pairwise

from .fretboard import Note, pitch_name
from .instruments import Instrument

EPS = 1e-6


def _groups(notes: list[Note]) -> list[list[Note]]:
    groups: list[list[Note]] = []
    for note in sorted(notes, key=lambda n: (round(n.start, 6), n.pitch)):
        if groups and abs(groups[-1][0].start - note.start) < EPS:
            groups[-1].append(note)
        else:
            groups.append([note])
    return groups


FOLDED = ("keyboard", "bowed", "brass")


def into_range(pitch: int, lo: int, hi: int) -> int:
    """The same note in the nearest octave the instrument can actually play.

    A line played up the neck, or a chord voicing that lands a fifth above the
    top string, is not a mistake to be dropped: it is a note an octave away
    from where it fits. Moving it keeps the music and loses nothing, which is
    what a player does without thinking about it.
    """
    for _ in range(8):
        if pitch < lo:
            pitch += 12
        elif pitch > hi:
            pitch -= 12
        else:
            return pitch
    # a range narrower than an octave cannot be reached by octaves at all; the
    # nearest edge is the honest answer, and the loop above is bounded so this
    # is reached rather than hung on
    return max(lo, min(hi, pitch))


def _fold(pitches: list[int], span: int) -> list[int]:
    """Bring a chord inside one hand by moving outliers an octave at a time."""
    if not pitches:
        return pitches
    pitches = sorted(pitches)
    for _ in range(8):
        if pitches[-1] - pitches[0] <= span:
            break
        middle = (pitches[0] + pitches[-1]) // 2
        if pitches[-1] - middle >= middle - pitches[0]:
            pitches[-1] -= 12
        else:
            pitches[0] += 12
        pitches.sort()
    return sorted(set(pitches))


def apply(notes: list[Note], instrument: Instrument, bpm: float) -> list[Note]:
    """Make the part obey the instrument. Order matters: pitch, then time."""
    kept: list[Note] = []
    for group in _groups(notes):
        pitches = sorted(into_range(n.pitch, instrument.lo, instrument.hi) for n in group)
        if instrument.model in FOLDED:
            pitches = _fold(pitches, instrument.span)
        if instrument.mono or instrument.polyphony == 1:
            pitches = pitches[len(pitches) // 2:len(pitches) // 2 + 1]
        if len(pitches) > instrument.polyphony:
            keep = [pitches[0], pitches[-1]]
            for pitch in pitches[1:-1]:
                if len(keep) < instrument.polyphony:
                    keep.append(pitch)
            pitches = sorted(keep[:instrument.polyphony])
        available: dict[int, Note] = {}
        for n in group:
            available.setdefault(n.pitch, n)      # first wins, as min() would
        for pitch in pitches:
            # the note already at this pitch is the nearest one, when there is
            # one; only a folded or dropped pitch needs the search
            source = available.get(pitch) or min(group, key=lambda n: abs(n.pitch - pitch))
            same = source.pitch == pitch
            velocity = instrument.vel(source.velocity)
            if same and velocity == source.velocity:
                # nothing about this note changes, so keep the one we were given
                # rather than building an identical copy
                kept.append(source)
                continue
            kept.append(Note(
                pitch=pitch, start=source.start, dur=source.dur,
                string=source.string if same else -1,
                fret=source.fret if same else -1,
                finger=source.finger if same else -1,
                position=source.position if same else -1,
                velocity=velocity,
                role=source.role, source=source.source))

    kept.sort(key=lambda n: (n.start, n.pitch))
    # no note longer than the next one in the same voice
    for index, note in enumerate(kept):
        limit = note.start + max(instrument.min_dur, note.dur)
        for after in range(index + 1, len(kept)):
            other = kept[after]
            if other.start >= limit:
                break
            if other.start > note.start and other.pitch == note.pitch:
                limit = other.start
                break
        if limit - note.start < note.dur:
            kept[index] = Note(pitch=note.pitch, start=note.start,
                               dur=max(instrument.min_dur, limit - note.start),
                               string=note.string, fret=note.fret,
                               finger=note.finger, position=note.position,
                               velocity=note.velocity, role=note.role,
                               source=note.source)

    if instrument.min_gap > 0:
        kept = _make_room(kept, instrument.min_gap)

    # a note shorter than the instrument needs is lengthened if there is room
    for index, note in enumerate(kept):
        if note.dur >= instrument.min_dur - EPS:
            continue
        # the notes are in start order, so the first later note on the same
        # pitch is the nearest one; nothing after it can be nearer
        limit = note.start + instrument.min_dur
        for after in range(index + 1, len(kept)):
            other = kept[after]
            if other.pitch == note.pitch and other.start > note.start:
                limit = other.start
                break
        room = limit - note.start
        if room > note.dur:
            kept[index] = Note(pitch=note.pitch, start=note.start,
                               dur=min(instrument.min_dur, room),
                               string=note.string, fret=note.fret,
                               finger=note.finger, position=note.position,
                               velocity=note.velocity, role=note.role,
                               source=note.source)
    return [n for n in kept if n.dur >= instrument.min_dur - EPS]


def _make_room(notes: list[Note], gap: float) -> list[Note]:
    """A bow or a breath needs silence before the next chord, not inside it."""
    groups = _groups(notes)
    out: list[Note] = []
    # The end of the previous chord is all this needs. Finding it by scanning
    # everything written so far made this quadratic in the length of the part.
    previous_end = 0.0
    for group in groups:
        start = group[0].start
        if out:
            end = previous_end
            start = max(start, end + gap)
        previous_end = start + max(n.dur for n in group)
        out.extend(Note(pitch=note.pitch, start=start, dur=note.dur,
                        string=note.string, fret=note.fret, finger=note.finger,
                        position=note.position, velocity=note.velocity,
                        role=note.role, source=note.source)
                   for note in group)
    return out


def check(notes: list[Note], instrument: Instrument, bpm: float) -> list[str]:
    problems: list[str] = []
    ordered = sorted(notes, key=lambda n: (n.start, n.pitch))

    for note in ordered:
        if not instrument.fits(note.pitch):
            problems.append(f"beat {note.start:g}: {pitch_name(note.pitch)} is outside "
                            f"the {instrument.name}'s range {instrument.lo}-{instrument.hi}")
        if note.dur < instrument.min_dur - EPS:
            problems.append(f"beat {note.start:g}: {note.dur:g} beats is shorter than "
                            f"the {instrument.name} can sound ({instrument.min_dur:g})")

    for group in _groups(ordered):
        if len(group) > instrument.polyphony:
            problems.append(f"beat {group[0].start:g}: {len(group)} notes at once, the "
                            f"{instrument.name} has {instrument.polyphony}")
        pitches = [n.pitch for n in group]
        if (instrument.model in FOLDED and pitches
                and max(pitches) - min(pitches) > instrument.span):
            problems.append(f"beat {group[0].start:g}: a "
                            f"{max(pitches) - min(pitches)} semitone stretch is wider "
                            f"than one hand ({instrument.span})")

    for previous, note in pairwise(ordered):
        if abs(note.start - previous.start) < EPS:
            continue                       # same chord, not two events
        if instrument.mono and note.start < previous.end - EPS:
            problems.append(f"beat {note.start:g}: the {instrument.name} is monophonic "
                            f"but two notes overlap")
        if instrument.min_gap > 0 and note.start < previous.end + instrument.min_gap - EPS:
            problems.append(f"beat {note.start:g}: no room to breathe between notes "
                            f"({instrument.min_gap:g} beats needed)")

    if not instrument.retrigger:
        for index, note in enumerate(ordered):
            for after in range(index + 1, len(ordered)):
                other = ordered[after]
                if other.start >= note.end:
                    break
                if other.pitch == note.pitch:
                    problems.append(f"beat {other.start:g}: {pitch_name(note.pitch)} "
                                    f"cannot be hit again while it is still sounding")

    return problems
