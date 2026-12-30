"""How tight the drums and the bass are, as a number.

The kick and the bass are the pair a listener feels first. When they land
together the band is tight; when the kick sits a hair off the bass note it is a
flam, and the low end turns to mud. This module scores that, so a change to the
drum writing can be argued about with a number instead of an opinion.

A kick is one of three things:

- shared: it lands on a bass note, which is the pocket
- an answer: it lands in a gap the bass left, which is syncopation, worth half
- a flam: it lands a hair off a bass note, which is worth less than nothing
"""
from __future__ import annotations

SAME_MOMENT = 1 / 64           # a kick and a bass note this close are one moment
FLAM = 1 / 16                  # closer than this but not on it is a flam


def score(kicks: list[float], bass: list[float]) -> float:
    """0 to 1: how much of the kick drum is in the pocket.

    A part with no bass has no pocket to be in: every kick would otherwise
    count as an answer to a bass line that is not there, and a drums-only part
    would claim half agreement with silence.
    """
    if not kicks or not bass:
        return 0.0
    shared = answers = flams = 0
    for kick in kicks:
        nearest = min((abs(kick - note) for note in bass), default=None)
        if nearest is None or nearest > FLAM:
            answers += 1
        elif nearest <= SAME_MOMENT:
            shared += 1
        else:
            flams += 1
    return max(0.0, min(1.0, (shared + 0.5 * answers - flams) / len(kicks)))


def words(value: float) -> str:
    """One line for the plan sheet: the number, and what it is made of."""
    if value >= 0.85:
        reading = "the kick and the bass are the same player"
    elif value >= 0.6:
        reading = "the kick follows the bass and answers it"
    elif value >= 0.3:
        reading = "the kick and the bass agree on the downbeats only"
    else:
        reading = "the kick is fighting the bass"
    return f"pocket {value:.2f}: {reading}"
