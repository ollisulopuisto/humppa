"""python3 -m humppa song ... : arrange a whole song, one band flowing through it."""
from __future__ import annotations

import argparse

from . import arrange, band, cli, smf, song
from . import fretboard as fb


def _section_line(line_notes: list[fb.Note], start_bar: int, end_bar: int,
                  bar_len: float) -> list[fb.Note]:
    """The line's notes that fall inside [start_bar, end_bar), reset to beat 0."""
    start = start_bar * bar_len
    end = end_bar * bar_len
    return [fb.Note(pitch=n.pitch, start=n.start - start, dur=n.dur,
                    velocity=n.velocity)
            for n in line_notes if start <= n.start < end]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="humppa song",
        description="Arrange a whole song: one band flowing through sections, "
                    "verse to chorus to bridge to ending.")
    tune = parser.add_mutually_exclusive_group(required=True)
    tune.add_argument("--demo", action="store_true",
                      help="use the built-in demo song (verse, chorus, bridge)")
    parser.add_argument("--out", default="song.mid",
                        help="where to write the arrangement")
    args = parser.parse_args(argv)

    raw = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
           for n in cli.demo_line().tracks[0].notes]
    line_notes = arrange.melody_of(raw)
    bpm = 96.0
    bar_len = 4.0

    # The demo song: verse laid back, chorus full tilt, bridge a ballad, final
    # chorus with strings. The demo line is sixteen bars; each section takes
    # its own four-bar slice, reset to beat 0. Each section is arranged with
    # its own take so the band changes shape from section to section.
    sections = [
        song.Section(
            name="verse",
            line=_section_line(line_notes, 0, 4, bar_len),
            bars=4,
            take=2,          # laid back: sparse, roomy
            energy=0.45,
            fill=True,
        ),
        song.Section(
            name="chorus",
            line=_section_line(line_notes, 4, 8, bar_len),
            bars=4,
            take=3,          # full tilt: everybody in, busy kit
            energy=0.85,
            fill=True,
        ),
        song.Section(
            name="bridge",
            line=_section_line(line_notes, 8, 12, bar_len),
            bars=4,
            take=6,          # ballad: held chords, slow bass, strings
            energy=0.60,
            fill=True,
        ),
        song.Section(
            name="chorus",
            line=_section_line(line_notes, 12, 16, bar_len),
            bars=4,
            take=5,          # full band: strings and shaker on top
            energy=0.85,
            fill=False,
        ),
    ]
    my_song = song.Song(sections=sections, bpm=bpm, bar_len=bar_len)
    arranged = song.arrange_song(my_song)

    # One track per part, in band order.
    tracks = [smf.Track(name="Line", channel=3,
                        notes=[smf.RawNote(n.pitch, n.start, n.dur, n.velocity, 3)
                               for n in arranged.line])]
    for role in band.BAND:
        item = arranged.parts.get(role)
        if item:
            tracks.append(cli.to_track(item.part, item.part.name))

    smf.write(args.out, smf.MidiFile(ppq=960, tempo=bpm, signature=(4, 4),
                                     tracks=tracks))
    print(f"{args.out}: {len(sections)} sections, {sum(s.bars for s in sections)} bars, "
          f"{len(arranged.findings)} clashes")
    for section in sections:
        print(f"  {section.name:8} take {section.take}: {band.TAKES[section.take].name}")
    for role in band.BAND:
        item = arranged.parts.get(role)
        if item:
            print(f"  {role:8} {(item.part.notes and len(item.part.notes)) or 0} notes")
    for finding in arranged.findings:
        print(f"  {finding.render()}")
    return 0
