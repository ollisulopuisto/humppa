"""python3 -m humppa song ... : arrange a whole song, one band flowing through it."""
from __future__ import annotations

import argparse

from . import band, cli, smf, song
from . import fretboard as fb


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

    line_notes = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur,
                          velocity=n.velocity)
                  for n in cli.demo_line().tracks[0].notes]
    bpm = 96.0
    bar_len = 4.0

    # The demo song: verse, chorus, bridge, chorus. Each section repeats the
    # demo line at its own energy, and the band carries across from one to the
    # next — the bass approaches the chorus's first chord, the drums fill into
    # it, and nothing clashes at the seams.
    sections = [
        song.Section(
            name="verse",
            line=line_notes,
            bars=4,
            energy=0.45,
            fill=True,
        ),
        song.Section(
            name="chorus",
            line=line_notes,
            bars=4,
            energy=0.85,
            fill=True,
        ),
        song.Section(
            name="bridge",
            line=line_notes,
            bars=4,
            energy=0.60,
            fill=True,
        ),
        song.Section(
            name="chorus",
            line=line_notes,
            bars=4,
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
    for role in band.BAND:
        item = arranged.parts.get(role)
        if item:
            print(f"  {role:8} {(item.part.notes and len(item.part.notes)) or 0} notes")
    for finding in arranged.findings:
        print(f"  {finding.render()}")
    return 0
