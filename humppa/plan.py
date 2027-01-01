"""The shared plan: key, sections, chords, and who owns which beats.

This is the part that keeps the band from competing. Each section names one
rhythm driver (guitar or keys); the other one holds texture. The bass owns the
low lane, the drums own the pulse, and the played line owns the top.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import decisions as decisionsmod
from . import form as formmod
from . import meter as metermod
from .decisions import Decision
from .harmony import Chord

BANDS = {
    "bass": (28, 45),
    "guitar": (45, 72),
    "keys": (55, 84),
    "line": (48, 84),
    "strings": (48, 91),
    "brass": (45, 84),
    "percussion": (0, 127),
}


@dataclass
class Section:
    name: str
    start_bar: int
    bars: int
    energy: float
    driver: str = "guitar"      # who plays rhythm; the other holds texture
    why: str = ""               # why this block is this long and this loud
    driver_why: str = ""        # why this part drives and the other holds
    state: str = "main"         # intro | main | break | ending
    fill: bool = False          # the last bar is where the fill goes

    @property
    def end_bar(self) -> int:
        return self.start_bar + self.bars


FILL_BARS = 4       # a fill in a shorter loop comes round before it is missed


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
    decisions: list[Decision] = field(default_factory=list)
    # the chord for the second half of a bar that carries two, or None
    halves: list = field(default_factory=list)
    # the metre as the file or the set stated it: (numerator, denominator). The
    # bar length in beats is derived from it, so a 6/8 bar is three quarter
    # notes wide and the sheet can say 6/8 instead of 3/4.
    signature: tuple[int, int] | None = None
    # a clip in Live plays round and round, so its last bar leads to its first
    loops: bool = False

    def next_chord(self, bar: int) -> Chord:
        """What the bar after this one plays; the end of a piece leads nowhere."""
        if bar + 1 < self.bars:
            return self.chords[bar + 1]
        return self.chords[0 if self.loops else bar]

    def turns_round(self, bar: int) -> bool:
        """Is this the last bar of a loop long enough to want a fill?"""
        return self.loops and bar == self.bars - 1 and self.bars >= FILL_BARS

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

    def chord_at(self, t: float) -> Chord:
        """The chord sounding at this beat: a busy bar can carry two."""
        bar = int(t // self.bar_len)
        bar = min(max(bar, 0), self.bars - 1)
        if (bar < len(self.halves) and self.halves[bar] is not None
                and t - bar * self.bar_len >= self.bar_len / 2 - 1e-9):
            return self.halves[bar]
        return self.chords[bar]

    def pulses(self) -> list[float]:
        """Where the bar is felt: the metre's pulses, or four-four's beats."""
        numerator, denominator = self.signature or (None, None)
        return metermod.pulses(self.bar_len, numerator, denominator)

    def in_band(self, instrument: str, pitch: int) -> bool:
        lo, hi = self.bands[instrument]
        return lo <= pitch <= hi

    def log(self, text: str) -> None:
        """A line of prose about the arrangement, kept with the decisions."""
        self.decisions.append(decisionsmod.note(text))

    def add_notes(self, lines: list[str]) -> None:
        for line in lines:
            self.log(line)

    def decide(self, kind: str, where: str, choice: str, why: str,
               source: str = "rules") -> Decision:
        """Record a decision with the reason the rule that made it had."""
        decision = Decision(kind=kind, where=where, choice=choice, why=why,
                            source=source)
        self.decisions.append(decision)
        return decision

    def whys(self) -> list[Decision]:
        return [d for d in self.decisions if d.kind != decisionsmod.NOTE]


def build_sections(bars: int, line=None, bar_len: float = 4.0) -> list[Section]:
    """The sections of the arrangement, read from the line when there is one.

    Without a line there is nothing to read a form from, and the grid stands:
    four-bar blocks with an energy per block. With a line, `form` names the
    phrases, the states and the bar the fill goes on.
    """
    if line is None:
        return _grid_sections(bars)
    return [Section(f.label, f.start_bar, f.bars, f.energy, "guitar",
                    why=f.why, state=f.state, fill=f.fill)
            for f in formmod.build_form(line, bars, bar_len)]


def _grid_sections(bars: int) -> list[Section]:
    if bars <= 4:
        return [Section("A", 0, bars, 0.45, "guitar",
                        why=f"the line is {bars} bar(s), too short to split")]
    blocks: list[Section] = []
    names = ["A", "B", "A", "C"]
    index = 0
    bar = 0
    while bar < bars:
        size = min(4, bars - bar)
        why = "four bars, the length the line repeats in"
        if bars - (bar + size) in (1, 2) and size == 4:
            size = bars - bar
            why = ("four bars plus the one or two left over, so the last "
                   "section is not a stub")
        if index == 0:
            energy = 0.45
            why += "; it opens at 0.45 and states the material"
        elif index % 2 == 1:
            energy = 0.85
            why += "; it lifts to 0.85, which is where the arrangement opens up"
        else:
            energy = 0.6
            why += "; it settles back to 0.60 after a lift"
        blocks.append(Section(names[min(index, len(names) - 1)], bar, size,
                              energy, "guitar", why=why))
        bar += size
        index += 1
    # the grid has no phrases to read, so every block but the last leads into
    # the next one and takes the fill on its last bar
    for block in blocks[:-1]:
        block.fill = True
    if blocks:
        blocks[-1].state = "ending" if len(blocks) > 1 else "main"
    return blocks
