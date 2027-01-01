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
    tune.add_argument("--in", dest="input", help="MIDI file with the line to arrange")
    parser.add_argument("--out", default="song.mid",
                        help="where to write the arrangement")
    parser.add_argument("--section-bars", type=int, default=4,
                        help="bars per section (default 4)")
    parser.add_argument("--take", type=int, default=None,
                        help="use this take for every section (0-6), overriding per-section takes")
    args = parser.parse_args(argv)

    bpm = 96.0
    bar_len = 4.0

    if args.demo:
        raw = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
               for n in cli.demo_line().tracks[0].notes]
        line_notes = arrange.melody_of(raw)
        total_bars = 16
        # The demo song: verse laid back, chorus full tilt, bridge a ballad,
        # final chorus with strings. Each section takes its own four-bar slice.
        take_cycle = [2, 3, 6, 5]  # laid back, full tilt, ballad, full band
        energies = [0.45, 0.85, 0.60, 0.85]
        names = ["verse", "chorus", "bridge", "chorus"]
        sections = []
        for i in range(4):
            start_bar = i * args.section_bars
            end_bar = start_bar + args.section_bars
            take = args.take if args.take is not None else take_cycle[i]
            sections.append(song.Section(
                name=names[i],
                line=_section_line(line_notes, start_bar, end_bar, bar_len),
                bars=args.section_bars,
                take=take,
                energy=energies[i],
                fill=i < 3,
            ))
    else:
        try:
            midi = smf.read(args.input)
        except (OSError, ValueError) as exc:
            print(f"cannot read {args.input}: {exc}")
            return 1
        raw = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
               for n in smf.melody_line(midi)]
        if not raw:
            print(f"cannot read {args.input}: it has no notes")
            return 1
        line_notes = arrange.melody_of(raw)
        total_bars = int(line_notes[-1].end / bar_len) + 1 if line_notes else 0
        if total_bars == 0:
            print(f"cannot read {args.input}: it has no bars")
            return 1
        # Split the line into equal sections, alternating laid back / full tilt.
        num_sections = (total_bars + args.section_bars - 1) // args.section_bars
        sections = []
        for i in range(num_sections):
            start_bar = i * args.section_bars
            end_bar = min(start_bar + args.section_bars, total_bars)
            take = args.take if args.take is not None else (i % 2)
            sections.append(song.Section(
                name=f"S{i+1}",
                line=_section_line(line_notes, start_bar, end_bar, bar_len),
                bars=end_bar - start_bar,
                take=take,
                energy=0.45 if i % 2 == 0 else 0.85,
                fill=i < num_sections - 1,
            ))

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
