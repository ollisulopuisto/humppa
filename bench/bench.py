"""How long the arranger takes, and where.

Two things are timed, both through `arrange.arrange_for_role`, which is what the
device and the command line both call:

  role   one part written against the played line (harmony, piano)
  band   five parts, each written against the parts before it: bass, electric
         guitar, piano, brass, drum kit. This is the device's whole job.

Every case is run several times and the median is reported, because a single run
on a shared machine says very little. Use the same process order and the same
machine when comparing before and after a change; the journal in
`.jules/bolt.md` was measured this way.

    python3 bench/bench.py
    python3 bench/bench.py --reps 9
    python3 bench/bench.py --bars 16 64 256
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, cli, instruments
from humppa import fretboard as fb

BAND = [("bass", "electric-bass"), ("rhythm", "electric-guitar"),
        ("harmony", "piano"), ("melody", "brass"), ("drums", "drum-kit")]


def make_line(bars: int) -> list[fb.Note]:
    """The demo line, repeated to fill the requested length."""
    phrase = [(n.pitch, n.start, n.dur) for n in cli.demo_line().tracks[0].notes]
    out = []
    for repeat in range(bars // 16 + 1):
        for pitch, start, dur in phrase:
            out.append(fb.Note(pitch=pitch, start=start + repeat * 64.0, dur=dur))
    return [n for n in out if n.start < bars * 4]


def one_role(line: list[fb.Note], bars: int) -> int:
    _, part, _, _, _ = arrange.arrange_for_role(
        line, 96.0, 4.0, bars, "harmony", instruments.INSTRUMENTS["piano"])
    return len(part.notes)


def whole_band(line: list[fb.Note], bars: int) -> int:
    existing: list[fb.Note] = []
    for role, slug in BAND:
        _, part, _, _, _ = arrange.arrange_for_role(
            line, 96.0, 4.0, bars, role, instruments.INSTRUMENTS[slug],
            existing=existing)
        existing = existing + part.notes
    return len(existing)


def measure(work, line, bars, reps):
    times = []
    for _ in range(reps):
        started = time.perf_counter()
        notes = work(line, bars)
        times.append(time.perf_counter() - started)
    return statistics.median(times), min(times), max(times), notes


def main() -> int:
    parser = argparse.ArgumentParser(description="time the arranger")
    parser.add_argument("--bars", type=int, nargs="+", default=[16, 64, 256])
    parser.add_argument("--reps", type=int, default=5)
    args = parser.parse_args()

    print(f"{'case':>6}  {'bars':>5}  {'notes':>6}  {'median':>9}  {'min':>8}  {'max':>8}")
    for bars in args.bars:
        line = make_line(bars)
        for name, work in (("role", one_role), ("band", whole_band)):
            med, low, high, notes = measure(work, line, bars, args.reps)
            print(f"{name:>6}  {bars:5}  {notes:6}  {med * 1000:8.1f}ms"
                  f"  {low * 1000:7.1f}ms  {high * 1000:7.1f}ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
