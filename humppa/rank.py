"""Write every take, count what is wrong with each, and put them in order.

A band takes about ten milliseconds to write, so writing all of them to compare
is cheap. What is compared is the take and not the seed: the writers settle
nearly everything by rule, and twenty seeds gave the same notes on eighteen of
the twenty bench lines, so choosing between seeds is choosing between copies.

The score is a count of faults, not a judgement of taste. Lower is better:

  clashes      what `collisions.check` finds between the parts
  unplayable   what the instruments and the hands on them refuse
  repetition   the share of bars that repeat a rhythm, 0 to 1, so it only ever
               decides between takes with the same number of faults

It is taken on the grid, before feel, which is where the checks hold.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import band as bandmod
from . import fretboard as fb
from . import physics, squareness


@dataclass(frozen=True)
class Score:
    clashes: int
    unplayable: int
    repetition: float

    @property
    def total(self) -> float:
        return self.clashes + self.unplayable + self.repetition

    def __str__(self) -> str:
        return (f"{self.total:6.2f}  clashes {self.clashes}, unplayable "
                f"{self.unplayable}, repetition {self.repetition:.2f}")


@dataclass(frozen=True)
class Ranked:
    take: int                 # counted from zero, as `arrange_band` takes it
    score: Score


def problems(played: bandmod.Band) -> list[str]:
    """What the players cannot do, each part against its own instrument."""
    bpm = played.plan.bpm
    out: list[str] = []
    for item in played.parts.values():
        if item.problems is not None:
            out += item.problems          # a section: each player checked alone
        elif item.instrument is not None:
            out += physics.check(item.part.notes, item.instrument, bpm)
            if item.instrument.board is not None:
                out += fb.validate(item.instrument.board, item.part.notes, bpm)
    return out


def score(played: bandmod.Band) -> Score:
    """One band's faults. Write it with `humanise=0`, or the drift counts too."""
    plan = played.plan
    return Score(len(played.findings), len(problems(played)),
                 squareness.measure_band(played, plan.bars, plan.bar_len)["repetition"])


def rank_takes(line: list[fb.Note], bpm: float, bar_len: float, bars: int,
               takes: list[int] | None = None, **options) -> list[Ranked]:
    """Every take of the line, fewest faults first; a tie keeps the takes' order.

    `options` go to `arrange_band` as they are, for the band that will be played:
    the metre, the key, whether it loops.
    """
    if takes is None:
        takes = list(range(len(bandmod.TAKES)))
    if not takes:
        raise ValueError("no takes to choose from")
    unknown = [take for take in takes if not 0 <= take < len(bandmod.TAKES)]
    if unknown:
        raise ValueError(f"no take {unknown[0]}: they count from 0 to "
                         f"{len(bandmod.TAKES) - 1}")
    grid = {**options, "humanise": 0.0, "swing": 0.0}
    ranked = [Ranked(take, score(bandmod.arrange_band(line, bpm, bar_len, bars,
                                                      take=take, **grid)))
              for take in takes]
    return sorted(ranked, key=lambda one: one.score.total)
