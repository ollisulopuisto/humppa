"""The scale a set is in, and the chords its own steps make.

Live names two dozen scales and a set can be in any of them. A scale is a root
plus a set of intervals, so everything the arranger needs follows from it: the
notes a line may use, and the triads its own steps make when you stack every
other note. Major and minor keep the pools harmony.py writes by hand, because
those carry the rock borrowings (bVII, bVI, bIII) the arrangement leans on.

AbletonOSC answers the set's root note and its scale name, not its intervals
(Song.scale_intervals is in the Live API but not in the control surface), so the
intervals here are the conventional ones for each name Live offers. A name that
is not here is reported by name rather than guessed at, so a set in a scale
humppa has never heard of says so instead of quietly arranging in another key.
"""
from __future__ import annotations

from dataclasses import dataclass

# Live 12's scale names, as its own typings list them, with the intervals each
# one stands for. The seven modes, the two minors, whole tone, diminished and
# the pentatonic/blues scales are the ones a set is almost always in.
KNOWN = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
    "harmonic minor": (0, 2, 3, 5, 7, 8, 11),
    "melodic minor": (0, 2, 3, 5, 7, 9, 11),
    "whole tone": (0, 2, 4, 6, 8, 10),
    "diminished": (0, 2, 3, 5, 6, 8, 9, 11),
    "major pentatonic": (0, 2, 4, 7, 9),
    "minor pentatonic": (0, 3, 5, 7, 10),
    "minor blues": (0, 3, 5, 6, 7, 10),
    "super locrian": (0, 1, 3, 4, 6, 8, 10),
    "hungarian minor": (0, 2, 3, 6, 7, 8, 11),
    "minor gypsy": (0, 2, 3, 6, 7, 8, 10),
    "spanish": (0, 1, 4, 5, 7, 8, 10),
    "bhairav": (0, 1, 4, 5, 7, 8, 11),
    "hirojoshi": (0, 2, 3, 7, 8),
    "hirajoshi": (0, 2, 3, 7, 8),
    "in-sen": (0, 1, 5, 7, 10),
    "iwato": (0, 1, 5, 6, 10),
    "kumoi": (0, 2, 3, 7, 9),
    "pelog": (0, 1, 3, 7, 8),
}


@dataclass(frozen=True)
class Scale:
    """A root and the intervals above it, with the name Live gave it."""

    root: int
    steps: tuple[int, ...]
    name: str = ""

    @property
    def pcs(self) -> tuple[int, ...]:
        return tuple((self.root + step) % 12 for step in self.steps)

    @property
    def mode(self) -> str:
        """The name the plan sheet prints, lower case: "A minor", "D dorian"."""
        return self.name.lower() or "major"


@dataclass(frozen=True)
class ScaleReading:
    """What the set said about its scale, and what humppa made of it."""

    scale: Scale | None = None
    name: str = ""

    def note(self) -> str:
        """One line for the plan sheet: the scale, or the one humppa cannot read."""
        from .harmony import PC_NAMES  # harmony imports this module, so late
        if self.scale is not None:
            return (f"key taken from the Live set: {PC_NAMES[self.scale.root]} "
                    f"{self.scale.mode}")
        if self.name:
            return (f"the Live set is in {self.name!r}, which humppa does not know: "
                    f"it guessed the key from the notes")
        return ""


def from_intervals(root: int, intervals, name: str = "") -> Scale | None:
    """A scale from a set of intervals, or None when they are not one."""
    if not 0 <= int(root) < 12:
        return None
    try:
        steps = tuple(int(step) for step in intervals)
    except (TypeError, ValueError):
        return None
    if len(steps) < 3 or any(not 0 <= step < 12 for step in steps):
        return None
    if tuple(sorted(set(steps))) != steps or steps[0] != 0:
        return None
    return Scale(root=int(root), steps=steps, name=name)


def by_name(root: int, name: str) -> Scale | None:
    """The scale Live calls `name`, on `root`. None when it is not one we know."""
    said = " ".join(str(name).split())
    steps = KNOWN.get(said.lower())
    if steps is None:
        return None
    # Live's names are title case ("Harmonic Minor", "In-Sen"), and a caller may
    # hand them over in any case: keep the one spelling the sheet prints
    return from_intervals(root, steps, name=said.title())
