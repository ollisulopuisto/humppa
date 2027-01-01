"""One line in, one band out. Song mode: many lines, one band, sections chained.

A song is a sequence of sections — verse, chorus, bridge — each with its own
line and chords. The band parts flow continuously across sections: the bass
approaches the next section's first chord, the drums fill into it, and the
parts stay in their registers. One take casts the whole song; the line changes,
the band stays.

Rules only: no model, no network, no dependencies outside the standard library.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import arrange, band, harmony
from .arrange import _raw
from .fretboard import Note as FBNote
from .harmony import Chord
from .plan import Plan
from .plan import Section as PlanSection


@dataclass
class Section:
    """One section of a song: a line, how long it is, how it is played.

    `line` is the melody for this section, starting at beat 0 of the section.
    `take` casts the band's styles for this section (a future opt-in: for now
    every section uses the song's take). `energy` overrides the section's
    loudness; when None it alternates quiet/loud/quiet so the song breathes.
    """

    line: list[FBNote]
    bars: int
    take: int = 0
    energy: float | None = None
    name: str = ""
    fill: bool = False


@dataclass
class Song:
    """A song: sections chained together, verse to chorus to bridge to ending.

    `bpm` and `bar_len` apply to every section. The band is arranged once
    against the whole song, so the parts flow from section to section instead
    of restarting each time.
    """

    sections: list[Section]
    bpm: float = 96.0
    bar_len: float = 4.0


def arrange_song(song: Song) -> band.Band:
    """Arrange a whole song: one band, many sections, transitions between them.

    Each section has its own line and chords. The band parts flow continuously
    across sections: the bass approaches the next section's first chord, the
    drums fill into it, and the parts stay in their registers.

    The demo line repeats across sections so the take is audible side by side;
    a real song passes different lines per section.
    """
    total_bars = sum(section.bars for section in song.sections)
    if total_bars == 0:
        raise ValueError("a song needs at least one section with bars")

    # Build the combined line: each section's line starts where the last ended.
    combined_line: list[FBNote] = []
    offset = 0.0
    for section in song.sections:
        combined_line.extend(
            FBNote(
                pitch=note.pitch,
                start=note.start + offset,
                dur=note.dur,
                velocity=note.velocity,
            )
            for note in section.line)
        offset += section.bars * song.bar_len

    # Detect the key from the first section, then harmonise every section in it.
    tonic: int | None = None
    mode: str | None = None
    all_chords: list[Chord] = []
    for section in song.sections:
        raw = _raw(section.line)
        if tonic is None or mode is None:
            tonic, mode, _ = harmony.detect_key(raw)
        candidates = harmony.harmonise(raw, tonic, mode, section.bars, song.bar_len)
        section_chords = [candidates[bar][0][0] for bar in range(section.bars)]
        all_chords.extend(section_chords)

    # Build plan sections: every section but the last takes a fill into the next.
    plan_sections: list[PlanSection] = []
    bar = 0
    for index, section in enumerate(song.sections):
        energy = section.energy if section.energy is not None else (
            0.45 if index % 2 == 0 else 0.85)
        plan_sections.append(
            PlanSection(
                name=section.name or f"S{index + 1}",
                start_bar=bar,
                bars=section.bars,
                energy=energy,
                driver="guitar",
                fill=section.fill or index < len(song.sections) - 1,
                state="main",
            )
        )
        bar += section.bars
    if plan_sections:
        plan_sections[-1].state = (
            "ending" if len(plan_sections) > 1 else "main")

    plan = Plan(
        bpm=song.bpm,
        bar_len=song.bar_len,
        bars=total_bars,
        tonic=tonic,
        mode=mode,
        sections=plan_sections,
        chords=list(all_chords),
    )
    plan.halves = [None] * plan.bars
    arrange.add_second_chords(plan, combined_line)

    return band.arrange_band(
        combined_line,
        song.bpm,
        song.bar_len,
        total_bars,
        tonic=tonic,
        mode=mode,
        plan=plan,
        loops=False,
    )
