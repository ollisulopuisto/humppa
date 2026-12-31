"""Meter helpers: which beats carry the bar, and which carry the backbeat.

Adapted from shuaige121/melody-to-arrangement (MIT), src/arranger/patterns/timing.py.
See THIRD_PARTY_NOTICES.md for the licence. The change here is that these take a
bare numerator, because the plan already knows its bar length in beats.
"""


def pulses(bar_len: float, numerator: int | None = None,
           denominator: int | None = None) -> list[float]:
    """The beats a bar is felt in, counted in quarter-note beats.

    This is what a pattern is written against. 3/4 is three pulses; 6/8 is two
    groups of three eighths, so its pulses are 0 and 1.5 quarter notes; 7/8 is
    2+2+3, so 0, 1 and 2; 9/8 and 12/8 follow the same grouping. A metre with a
    denominator of 4 is one pulse per beat. Without a signature the bar length
    is the only thing there is to go on.
    """
    if numerator and denominator:
        if denominator == 8:
            # eighths are felt in groups of three where the metre says so
            if numerator in (6, 9, 12):
                return [1.5 * index for index in range(numerator // 3)]
            if numerator == 7:
                return [0.0, 1.0, 2.0]
            return [0.0]
        step = 4.0 / denominator      # the denominator's beat, in quarter notes
        return [step * index for index in range(numerator)]
    if abs(bar_len - 4.0) < 1e-9:
        return [0.0, 1.0, 2.0, 3.0]
    if bar_len >= 4.0:
        return [0.0, bar_len / 2]
    return [float(index) for index in range(max(1, int(bar_len + 1e-9)))]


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
