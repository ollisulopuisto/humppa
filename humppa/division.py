"""Who plays which note of the chord.

A bass, a guitar and a piano all sounding the root is not harmony, it is the
same note three times and louder. The division pass takes a finished part and
moves any note that doubles a pitch class another part is already sounding onto
another tone of the chord, so each instrument holds its own share: the bass says
which chord it is, and the others divide what is left between them.

Which part gives way is a musical decision, not a technical one, and it is one
line: YIELDS. The default has the guitar move off the bass's root, because a
power chord with the root in it is a doubled root by definition. The other
answer, the bass taking the fifth and leaving the root to the guitar, is the
same rule with one word changed.
"""
from __future__ import annotations

from dataclasses import replace

from . import fretboard as fb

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
    out: list[fb.Note] = []
    moved = 0
    dropped = 0
    for note in notes:
        # the line counts too: a guitar playing the note the singer is singing
        # is the same doubling as a guitar playing the bass's root
        # the window is inset by a flam at each end: a note that ends exactly
        # where this one starts is not sounding with it, and one that starts
        # where this one ends is not either
        heard = {pitch % 12
                 for name, pitch in space.sounding(note.start + FLAM,
                                                   max(0.01, note.dur - FLAM))
                 if name not in (role, "drums")}
        if note.pitch % 12 not in heard:
            out.append(note)
            continue
        chord = plan.chord_at(note.start)
        free = [pc for pc in chord.pcs if pc not in heard]
        if board is not None:
            # an instrument with a board loses the doubled note rather than
            # moving it: a power chord without its root is still the chord, and
            # a note moved on the neck would need a new fingering to be playable
            dropped += 1
            continue
        if not free:
            # nothing else to play, so the doubling stays: a missing tone is a
            # worse chord than a doubled one
            out.append(note)
            continue
        candidates = [pitch for pitch in range(band[0], band[1] + 1)
                      if pitch % 12 in free]
        pitch = min(candidates, key=lambda p: (abs(p - note.pitch), p))
        out.append(replace(note, pitch=pitch))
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
        heard = _Heard({**fixed, **taken})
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
        heard = {note.pitch % 12 for name, notes in out.items() if name != "keys"
                 for note in notes if start <= note.start < end}
        missing = [pc for pc in wanted if pc not in heard]
        inside = [note for note in keys if start <= note.start < end]
        if not missing or not inside:
            continue
        for pc in missing:
            top = max(inside, key=lambda note: note.pitch)
            choices = [p for p in range(lo, hi + 1) if p % 12 == pc]
            if not choices:
                continue
            pitch = min(choices, key=lambda p: abs(p - top.pitch))
            keys[keys.index(top)] = replace(top, pitch=pitch)
            plan.decide("division", f"the keys, bar {bar + 1}",
                        f"keeps the {fb.pitch_name(pitch)}",
                        "the division left the chord without the tone that names "
                        "it, and a chord with no third has no quality")
    return out


class _Heard:
    """What the other parts are sounding, as split() asks for it."""

    def __init__(self, parts: dict):
        self.parts = parts

    def sounding(self, start, dur):
        return [(name, note.pitch) for name, notes in self.parts.items()
                for note in notes
                if note.start < start + dur and start < note.start + note.dur]
