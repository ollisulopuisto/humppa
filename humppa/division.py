"""Who plays which note of the chord.

A bass, a guitar and a piano all sounding the root is not harmony, it is the
same note three times and louder. The division pass takes a finished part and
moves any note that doubles a pitch class another part is already sounding onto
another tone of the chord, so each instrument holds its own share: the bass says
which chord it is, and the others divide what is left between them.

What counts as a doubling depends on what the part is for. The guitar plays
power chords, one class at a time, and its root an octave under the bass's is
the same note said twice: it divides by class and drops what it cannot move. The
keys comp, and a chord is the job: they move a note only when another part plays
it at the very same pitch, and they never put two of their own notes on one
pitch. A pass that took the keys apart class by class would leave one tone where
a triad belongs, which is the same note three times with the chord thrown away.

Which part gives way is a musical decision, not a technical one, and it is one
line: YIELDS. The default has the guitar move off the bass's root, because a
power chord with the root in it is a doubled root by definition. The other
answer, the bass taking the fifth and leaving the root to the guitar, is the
same rule with one word changed.
"""
from __future__ import annotations

from dataclasses import replace

from . import fretboard as fb
from .space import BUCKET, Space

# The parts that share the chord, by the name they are known in the space.
DIVIDED = ("bass", "guitar", "keys")

# Which of them moves when two are playing the same pitch class. "guitar" keeps
# the root with the bass; "bass" hands the root to the guitar and takes the fifth.
YIELDS = "guitar"

# Two notes this close are one moment: a doubling shorter than this is not heard
# as a doubling, and treating it as one makes the two ways in disagree.
FLAM = 0.05


def split(notes: list[fb.Note], instrument, space, plan, role: str) -> list[fb.Note]:
    """Take this part's doubled notes off the tones another part is sounding."""
    if role not in DIVIDED:
        return notes
    if role == "bass" and YIELDS != "bass":
        # the bass is what says which chord it is, so it does not give way, not
        # even to the melody: a bass an octave under the tune is not a doubling
        return notes
    band = plan.bands.get(role)
    if band is None and instrument is not None:
        band = (instrument.lo, instrument.hi)
    if band is None:
        return notes
    board = getattr(instrument, "board", None)
    # a part with a board plays one class at a time, and its root an octave under
    # the bass is the same note being said twice: it divides by class and drops
    # what it cannot move. A part without one comps, and a chord is the job, so
    # it moves only off a note another part plays at the very same pitch. The
    # bass has a board, but when it is the one giving way it is asked to take the
    # fifth, not to stop playing, so it moves like a part without one.
    by_class = board is not None
    moves = board is None or role == "bass"
    kept = _Kept()
    out = kept.notes
    moved = 0
    dropped = 0
    for note in sorted(notes, key=lambda one: (one.start, one.pitch)):
        # the line counts too: a guitar playing the note the singer is singing
        # is the same doubling as a guitar playing the bass's root
        # the window is inset by a flam at each end: a note that ends exactly
        # where this one starts is not sounding with it, and one that starts
        # where this one ends is not either
        heard = [pitch for name, pitch in space.sounding(note.start + FLAM,
                                                         max(0.01, note.dur - FLAM))
                 if name not in (role, "drums")]
        if by_class:
            doubled = any(other % 12 == note.pitch % 12 for other in heard)
        else:
            doubled = note.pitch in heard
        if role == "guitar" and YIELDS == "bass":
            # the other answer: the bass takes the fifth, so the guitar leaves it
            # rather than holding it against a bass that is asked to play it
            chord_here = plan.chord_at(note.start)
            fifth = (chord_here.root + 7) % 12
            if fifth in chord_here.pcs and note.pitch % 12 == fifth:
                doubled = True
        # the part's own notes count as taken: three keys notes on one moment
        # must not all land on the last tone of the chord and become one note
        # played three times, which is the doubling this pass exists to remove
        near = kept.overlapping(note.start, note.start + note.dur)
        mine = {other.pitch % 12 for other in near}
        if not doubled:
            if not by_class and note.pitch in {other.pitch for other in near}:
                # a comping part already says this pitch here, and saying it
                # twice is not a chord
                dropped += 1
                continue
            kept.append(note)
            continue
        heard_classes = {pitch % 12 for pitch in heard}
        chord = plan.chord_at(note.start)
        free = [pc for pc in chord.pcs if pc not in heard_classes and pc not in mine]
        if not free:
            # nothing else to play. The bass keeps playing: a chord with no bass
            # in it is worse than a bass on a tone someone else has. Everything
            # else loses the note, because a note it cannot move is either a
            # power chord short of its root or a unison with the tune.
            if by_class and role == "bass":
                kept.append(note)
            else:
                dropped += 1
            continue
        if not moves:
            # an instrument with a board loses the doubled note rather than
            # moving it: a power chord without its root is still the chord, and
            # a note moved on the neck would need a new fingering to be playable
            dropped += 1
            continue
        candidates = [pitch for pitch in range(band[0], band[1] + 1)
                      if pitch % 12 in free]
        pitch = min(candidates, key=lambda p: (abs(p - note.pitch), p))
        kept.append(replace(note, pitch=pitch))
        moved += 1
    if moved or dropped:
        said = []
        if moved:
            said.append(f"{moved} note(s) moved onto a tone nobody else had")
        if dropped:
            said.append(f"{dropped} doubled note(s) left out")
        plan.decide("division", f"the {role}",
                    ", ".join(said),
                    "a pitch class another part is already sounding is a doubled "
                    "note, and a doubled note is volume rather than harmony")
    return out


def reconcile(parts: dict, plan, instruments: dict) -> dict:
    """Divide the chord, one part at a time, in the order the band writes them.

    Each part moves off the pitch classes the parts before it are already
    sounding, so the bass takes the root, the guitar takes what is left, and the
    keys take what is left after both. Which part comes first is the one musical
    decision here: YIELDS says who gives way, and it decides the order rather
    than the rule.
    """
    order = ("guitar", "bass", "keys") if YIELDS == "bass" else ("bass", "guitar", "keys")
    taken: dict[str, list] = {}
    # everything that is not being divided — the played line above all — is
    # heard from the start, so a part never moves onto the singer's note
    fixed = {name: notes for name, notes in parts.items() if name not in order}
    out = dict(parts)
    for name in order:
        if name not in parts:
            continue
        heard = _heard({**fixed, **taken})
        out[name] = split(parts[name], instruments.get(name), heard, plan, name)
        taken[name] = out[name]
    return _keep_the_third(out, plan)


def _keep_the_third(parts: dict, plan) -> dict:
    """Put back the tone that names the chord where the division took it away.

    A chord without its third has no quality and a chord without its root has no
    name: the ear cannot tell major from minor, or F from Am. Moving notes off
    each other is worth that risk only if the tones that name the chord survive,
    so any bar that lost one gets it back on the keys, in the keys' own band.
    """
    out = dict(parts)
    keys = out.get("keys")
    if not keys:
        return out
    lo, hi = plan.bands.get("keys", (0, 127))
    for bar in range(plan.bars):
        start, end = bar * plan.bar_len, (bar + 1) * plan.bar_len
        chord = plan.chord_at(start)
        wanted = [chord.root]
        third = next((pc for pc in chord.pcs if pc != chord.root), None)
        if third is not None:
            wanted.append(third)
        # the melody is not the band: a root only the line plays is a root the
        # chord does not have, and the keys are where it goes back. The keys'
        # own notes count, or a tone they already play would be restored onto
        # itself and the chord would come out lower than it went in
        heard = {note.pitch % 12 for name, notes in out.items()
                 if name in DIVIDED
                 for note in notes if start <= note.start < end}
        missing = [pc for pc in wanted if pc not in heard]
        inside = [note for note in keys if start <= note.start < end]
        if not missing or not inside:
            continue
        for pc in missing:
            top = max(inside, key=lambda note: note.pitch)
            held = {note.pitch for note in inside}
            choices = [p for p in range(lo, hi + 1) if p % 12 == pc and p not in held]
            if not choices:
                continue
            pitch = min(choices, key=lambda p: abs(p - top.pitch))
            keys[keys.index(top)] = replace(top, pitch=pitch)
            plan.decide("division", f"the keys, bar {bar + 1}",
                        f"keeps the {fb.pitch_name(pitch)}",
                        "the division left the chord without the tone that names "
                        "it, and a chord with no third has no quality")
    return out


def _heard(parts: dict) -> Space:
    """What the other parts are sounding, indexed the way Space indexes it.

    `split` asks this once per note of the part it is dividing, so the answer
    has to be the cheap one: notes filed under the quarter-beat slots they
    sound through, and a window reads only the slots it touches. Scanning every
    note of every part here made the whole band quadratic in the length of the
    music, which is the lesson Space already learned for its own query.
    """
    space = Space()
    for name, notes in parts.items():
        space.add(name, notes)
    return space


class _Kept:
    """The notes this pass has kept so far, filed under the beats they sound through.

    `split` asks twice per note whether something it has already kept sounds
    with it, and walking the kept notes to answer made the pass quadratic in
    the length of the part as well.
    """

    def __init__(self) -> None:
        self.notes: list[fb.Note] = []
        self._buckets: dict[int, list[fb.Note]] = {}

    def append(self, note: fb.Note) -> None:
        self.notes.append(note)
        first = int(note.start / BUCKET)
        last = int((note.start + note.dur) / BUCKET)
        for index in range(first, last + 1):
            self._buckets.setdefault(index, []).append(note)

    def overlapping(self, start: float, end: float) -> list[fb.Note]:
        seen: set[int] = set()
        out: list[fb.Note] = []
        for index in range(int(start / BUCKET), int(end / BUCKET) + 1):
            for note in self._buckets.get(index, ()):
                if id(note) in seen:
                    continue
                if note.start < end and start < note.start + note.dur:
                    seen.add(id(note))
                    out.append(note)
        return out
