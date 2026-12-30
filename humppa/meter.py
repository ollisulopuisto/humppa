"""Meter helpers: which beats carry the bar, and which carry the backbeat.

Adapted from shuaige121/melody-to-arrangement (MIT), src/arranger/patterns/timing.py.
See THIRD_PARTY_NOTICES.md for the licence. The change here is that these take a
bare numerator, because the plan already knows its bar length in beats.
"""


def primary_beats(numerator: int) -> list[int]:
    """The beats a kick or a bass root belongs on."""
    if numerator >= 6:
        return [0, numerator // 2]
    if numerator >= 4:
        return [0, 2]
    return [0]


def backbeat(numerator: int) -> list[int]:
    """Where the snare goes."""
    if numerator >= 6:
        return [numerator // 2]
    if numerator == 3:
        return [1]
    return [beat for beat in (1, 3) if beat < numerator]


def offbeat(beat: float, numerator: int) -> bool:
    """True for the second half of a beat, used for hats and swing."""
    return abs(beat - int(beat) - 0.5) < 1e-6
