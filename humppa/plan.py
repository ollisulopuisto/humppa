"""The shared plan: key, sections, chords, and who owns which beats.

This is the part that keeps the band from competing. Each section names one
rhythm driver (guitar or keys); the other one holds texture. The bass owns the
low lane, the drums own the pulse, and the played line owns the top.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .harmony import Chord

BANDS = {
    "bass": (28, 45),
    "guitar": (45, 72),
    "keys": (55, 84),
    "line": (48, 84),
}


@dataclass
class Section:
    name: str
    start_bar: int
    bars: int
    energy: float
    driver: str = "guitar"      # who plays rhythm; the other holds texture

    @property
    def end_bar(self) -> int:
        return self.start_bar + self.bars


@dataclass
class Plan:
    bpm: float
    bar_len: float
    bars: int
    tonic: int
    mode: str
    sections: list[Section]
    chords: list[Chord]
    bands: dict = field(default_factory=lambda: dict(BANDS))
    decisions: list[str] = field(default_factory=list)

    def section_of(self, bar: int) -> Section:
        for s in self.sections:
            if s.start_bar <= bar < s.end_bar:
                return s
        return self.sections[-1]

    def attacks(self, instrument: str, section: Section) -> tuple[float, ...]:
        """The beats this part attacks on in a bar, inside this bar's length.

        The patterns are written in four-four. A bar of three beats has no beat
        3.5, and a pattern that kept it would put the note in the next bar and,
        on the last bar, past the end of the piece.
        """
        return tuple(beat for beat in self._attacks(instrument, section)
                     if beat < self.bar_len - 1e-9)

    def _attacks(self, instrument: str, section: Section) -> tuple[float, ...]:
        energy = section.energy
        if instrument == "bass":
            if energy < 0.7:
                return (0.0, 1.5, 2.0, 3.5)
            return (0.0, 1.0, 2.0, 3.0, 3.5)
        if instrument == "guitar":
            if section.driver != "guitar":
                return (0.0,)
            return (1.0, 3.0) if energy < 0.7 else (0.0, 0.5, 1.0, 1.5,
                                                   2.0, 2.5, 3.0, 3.5)
        if instrument == "keys":
            if section.driver != "keys":
                return (0.0, 2.0)
            return (0.0, 2.0) if energy < 0.7 else (0.0, 1.0, 2.0, 3.0)
        return ()

    def in_band(self, instrument: str, pitch: int) -> bool:
        lo, hi = self.bands[instrument]
        return lo <= pitch <= hi

    def log(self, text: str) -> None:
        self.decisions.append(text)


def build_sections(bars: int) -> list[Section]:
    if bars <= 4:
        return [Section("A", 0, bars, 0.45, "guitar")]
    blocks: list[Section] = []
    names = ["A", "B", "A", "C"]
    index = 0
    bar = 0
    while bar < bars:
        size = min(4, bars - bar)
        if bars - (bar + size) in (1, 2) and size == 4:
            size = bars - bar
        energy = 0.45 if index == 0 else (0.85 if index % 2 == 1 else 0.6)
        blocks.append(Section(names[min(index, len(names) - 1)], bar, size,
                              energy, "guitar"))
        bar += size
        index += 1
    return blocks
