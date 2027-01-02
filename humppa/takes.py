"""python3 -m humppa takes ... : write every take of a tune as its own MIDI file."""
from __future__ import annotations

import argparse
from pathlib import Path

from . import arrange, band, cli, rank, smf
from . import fretboard as fb

NAMES = {"bass": "Bass", "rhythm": "Guitar", "harmony": "Keys", "lead": "Counter",
         "drums": "Drums", "strings": "String Section", "percussion": "Percussion"}


def tracks_for(played: band.Band) -> list[smf.Track]:
    """The line and every arranged part, one track each, extra voices included."""
    line = [smf.RawNote(n.pitch, n.start, n.dur, n.velocity, 3) for n in played.line]
    tracks = [smf.Track(name="Line", channel=3, notes=line)]
    tracks.extend(cli.to_track(played.parts[role].part, name)
                  for role, name in NAMES.items() if role in played.parts)
    return tracks


def _file(midi: smf.MidiFile, played: band.Band) -> smf.MidiFile:
    """The line and the band around it, in the tune's own tempo and metre."""
    return smf.MidiFile(ppq=midi.ppq, tempo=played.plan.bpm, signature=midi.signature,
                        tracks=tracks_for(played))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="humppa takes", description="Every way the band can play your line, one "
                                         "MIDI file each, for listening side by side.")
    tune = parser.add_mutually_exclusive_group(required=True)
    tune.add_argument("--in", dest="input", help="MIDI file with the line you played")
    tune.add_argument("--demo", action="store_true", help="use the built-in A minor line")
    parser.add_argument("--out-dir", default="takes", help="the folder to write into")
    parser.add_argument("--best", action="store_true",
                        help="write only the take with the lowest score")
    args = parser.parse_args(argv)

    try:
        midi = cli.demo_line() if args.demo else smf.read(args.input)
    except (OSError, ValueError) as exc:
        print(f"cannot read {args.input}: {exc}")
        return 1
    line = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in smf.melody_line(midi)]
    if not line:
        print(f"cannot read {args.input}: it has no notes")
        return 1

    numerator, denominator = midi.signature
    bar_len = numerator * 4.0 / denominator
    bars = arrange.bars_for(max(n.end for n in line), bar_len)
    folder = Path(args.out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    bpm = float(midi.tempo or 120.0)
    ranked = rank.rank_takes(line, bpm, bar_len, bars, metre=midi.signature, loops=True)
    wanted = [ranked[0].take] if args.best else range(len(band.TAKES))
    for index in wanted:
        number, take = index + 1, band.TAKES[index]
        # the same band a press writes into Live: the last bar loops into the
        # first and takes the fill that leads there, or the file is a different
        # arrangement from the one he hears
        played = band.arrange_band(line, bpm, bar_len, bars,
                                   metre=midi.signature, take=index, loops=True)
        path = folder / f"{number} {take.name}.mid"
        smf.write(str(path), _file(midi, played))
        print(f"{path}: {take.note}")
    print("lowest score first, which is fewest faults and not best music:")
    for one in ranked:
        print(f"  {one.take + 1} {band.TAKES[one.take].name:<13} {one.score}")
    return 0
