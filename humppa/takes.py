"""python3 -m humppa takes ... : write every take of a tune as its own MIDI file."""
from __future__ import annotations

import argparse
from pathlib import Path

from . import arrange, band, cli, smf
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
    for number, take in enumerate(band.TAKES, 1):
        # the same band a press writes into Live: the last bar loops into the
        # first and takes the fill that leads there, or the file is a different
        # arrangement from the one he hears
        played = band.arrange_band(line, float(midi.tempo or 120.0), bar_len, bars,
                                   metre=midi.signature, take=number - 1, loops=True)
        path = folder / f"{number} {take.name}.mid"
        smf.write(str(path), _file(midi, played))
        print(f"{path}: {take.note}")
    return 0
