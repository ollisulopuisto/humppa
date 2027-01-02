"""One line in, one band out. Song mode: many lines, one band, sections chained.

A song is a sequence of sections — verse, chorus, bridge — each with its own
line, chords, take, energy, key (modulation), and instrumentation. Each section
is arranged independently with its own take casting the band's styles, so the
verse can be laid back while the chorus is full tilt. The parts flow
continuously across sections: the bass approaches the next section's first
chord, the drums fill into it, and the parts stay in their registers.

Rules only: no model, no network, no dependencies outside the standard library.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from . import arrange, band, collisions, harmony
from . import explore as exploremod
from .arrange import _raw
from .fretboard import Note as FBNote
from .harmony import Chord
from .parts import Part
from .plan import Plan
from .plan import Section as PlanSection


@dataclass
class Section:
    """One section of a song: a line, how long it is, how it is played.

    `line` is the melody for this section, starting at beat 0 of the section.
    `take` casts the band's styles for this section: 0 is straight, 1 is strut,
    2 is laid back, 3 is full tilt, and the opt-in takes follow. `energy`
    overrides the section's loudness; when None it alternates quiet/loud so
    the song breathes. `fill` puts a fill on the section's last bar.
    `key_change`, when given, modulates this section to (tonic_pc, mode) — a
    key change relative to the song's home key. `instruments`, when given,
    overrides the default instrument for any role (bass, rhythm, harmony,
    drums, strings, brass, percussion). `radiohead` harmonises this section
    with Radiohead's non-functional colour chords: chromatic mediants,
    suspended dominants, added extensions — chords that float rather than land.
    """

    line: list[FBNote]
    bars: int
    take: int = 0
    energy: float | None = None
    name: str = ""
    fill: bool = False
    key_change: tuple[int, str] | None = None
    instruments: dict[str, str] | None = None
    radiohead: bool = False


@dataclass
class Song:
    """A song: sections chained together, verse to chorus to bridge to ending.

    `bpm` and `bar_len` apply to every section. Each section is arranged with
    its own take, so the verse can be laid back while the chorus is full tilt.
    """

    sections: list[Section]
    bpm: float = 96.0
    bar_len: float = 4.0


def _slice_plan(plan: Plan, start_bar: int, end_bar: int) -> Plan:
    """A plan covering only bars [start_bar, end_bar), for one section."""
    sections = [
        replace(s, start_bar=s.start_bar - start_bar)
        for s in plan.sections
        if start_bar <= s.start_bar < end_bar
    ]
    halves = plan.halves[start_bar:end_bar] if plan.halves else None
    return Plan(
        bpm=plan.bpm,
        bar_len=plan.bar_len,
        bars=end_bar - start_bar,
        tonic=plan.tonic,
        mode=plan.mode,
        sections=sections,
        chords=list(plan.chords[start_bar:end_bar]),
        halves=halves,
        signature=plan.signature,
    )


def _offset_notes(notes: list[FBNote], offset: float) -> list[FBNote]:
    return [replace(note, start=note.start + offset) for note in notes]


def arrange_song(song: Song, explore: str | None = None) -> band.Band:
    """Arrange a whole song: one band, many sections, transitions between them.

    Each section is arranged independently with its own take, so the verse can
    be laid back while the chorus is full tilt. Each section may modulate to a
    new key and override any instrument. The parts flow continuously across
    sections: the bass approaches the next section's first chord, the drums
    fill into it, and the parts stay in their registers.

    Returns a single Band whose parts hold every section's notes, offset into
    song time. Cross-section collisions are checked once everything is stitched.
    """
    total_bars = sum(section.bars for section in song.sections)
    if total_bars == 0:
        raise ValueError("a song needs at least one section with bars")

    # Build the combined line: each section's line starts where the last ended.
    combined_line: list[FBNote] = []
    offset = 0.0
    for section in song.sections:
        combined_line.extend(
            replace(note, start=note.start + offset) for note in section.line
        )
        offset += section.bars * song.bar_len

    # Detect the home key from the first section, then harmonise every section
    # in its own key (modulated or not).
    home_tonic: int | None = None
    home_mode: str | None = None
    all_chords: list[Chord] = []
    for section in song.sections:
        raw = _raw(section.line)
        if home_tonic is None or home_mode is None:
            home_tonic, home_mode, _ = harmony.detect_key(raw)
        section_tonic, section_mode = (
            section.key_change if section.key_change else (home_tonic, home_mode))
        pool = harmony.radiohead_pool(section_tonic, section_mode) \
            if section.radiohead else None
        explored = None
        explore_level = None
        if explore:
            explored_pool, explored = exploremod._pool_for_level(
                section_tonic, section_mode, explore)
            explore_level = explore
            pool = harmony.merge_pools(pool or [], explored_pool)
        candidates = harmony.harmonise(raw, section_tonic, section_mode,
                                       section.bars, song.bar_len, pool=pool,
                                       explored=explored, explore_level=explore_level)
        section_chords = [candidates[bar][0][0] for bar in range(section.bars)]
        all_chords.extend(section_chords)

    # Build combined plan sections: every section but the last takes a fill
    # into the next, so the drums fill and the bass approaches at each seam.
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
        tonic=home_tonic if home_tonic is not None else 9,
        mode=home_mode if home_mode is not None else "minor",
        sections=plan_sections,
        chords=list(all_chords),
    )
    plan.halves = [None] * plan.bars
    arrange.add_second_chords(plan, combined_line)
    # the piano sits above the sung line: arrange_band sets this per section,
    # and the combined plan needs it for the final collision check
    plan.bands["keys"] = (64, 88)

    # Arrange each section independently with its own take and instruments,
    # then stitch the parts together into one band. A section's notes are
    # relative to its own bar 0, so they are offset into song time when
    # collected.
    combined_parts: dict[str, list[FBNote]] = {}
    section_bands: list[band.Band] = []
    offset = 0.0
    for section in song.sections:
        start_bar = int(offset / song.bar_len)
        end_bar = start_bar + section.bars
        sliced_plan = _slice_plan(plan, start_bar, end_bar)
        sliced_plan.bands["keys"] = (64, 88)

        section_line = [replace(note, start=note.start) for note in section.line]

        section_tonic = (section.key_change[0] if section.key_change
                         else home_tonic)
        section_mode = (section.key_change[1] if section.key_change
                        else home_mode)
        section_band = band.arrange_band(
            section_line,
            song.bpm,
            song.bar_len,
            section.bars,
            tonic=section_tonic,
            mode=section_mode,
            plan=sliced_plan,
            loops=False,
            take=section.take,
            instrument_overrides=section.instruments,
        )
        section_bands.append(section_band)

        for role, item in section_band.parts.items():
            combined_parts.setdefault(role, []).extend(
                _offset_notes(item.part.notes, offset)
            )

        offset += section.bars * song.bar_len

    # Build one Band holding every section's notes.
    combined = band.Band(plan=plan, line=combined_line, take=band.TAKES[0])

    for role, notes in combined_parts.items():
        inst = next(
            (sb.parts[role].instrument for sb in section_bands if role in sb.parts),
            None,
        )
        style = next(
            (sb.parts[role].style for sb in section_bands if role in sb.parts),
            None,
        )
        part = Part(name=role.title(), instrument=role, notes=notes)
        combined.parts[role] = band.BandPart(role, inst, part, style)

    # Cross-section collisions: check the whole stitched band at once.
    for sb in section_bands:
        for key, (lo, hi) in sb.plan.bands.items():
            if key in plan.bands:
                cur_lo, cur_hi = plan.bands[key]
                plan.bands[key] = (min(cur_lo, lo), max(cur_hi, hi))
            else:
                plan.bands[key] = (lo, hi)
    role_to_instrument = {"bass": "bass", "rhythm": "guitar", "harmony": "keys",
                          "drums": "drums", "strings": "strings", "brass": "brass",
                          "percussion": "percussion", "lead": "line"}
    checked = {"line": combined_line}
    for role, notes in combined_parts.items():
        checked[role_to_instrument.get(role, role)] = notes
    combined.findings = collisions.check(plan, checked)

    return combined
