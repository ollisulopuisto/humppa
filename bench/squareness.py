"""Numbers that catch a square band, for every render of the bench lines.

The five numbers are deliberately plain and reproducible:

  repetition      share of repeated rhythm bars within each band part, with
                  (onset, length) quantised to sixteenths; 0..1, higher is
                  squarer (two identical bars in a part = 1).
  syncopation     mean off-beatness of band note onsets (0 on a beat, 0.5 in a
                  between-quarter position, 1 on the half-beat); 0..1, higher is
                  less metrically square.
  density_contour coefficient of variation of the number of band notes in each
                  bar; 0 is one flat density, higher means the arrangement
                  breathes or builds.
  register_contour standard deviation, in semitones, of each bar's mean pitch
                  among pitched band parts; 0 is a flat register, higher means
                  the register moves.
  distinct_fills  number of different drum patterns in the last bar of each
                  four-bar phrase (or the last bar of a shorter line); more
                  distinct fills means fewer copied ones.

The input line is not counted as one of the band parts. The numbers work on the
same plain render a listening session holds, and on a band.Band directly.

    python3 bench/squareness.py
    python3 bench/squareness.py . origin/main
    python3 bench/squareness.py origin/main --out bench/baseline.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import listen
from lines import LINES

BAND_ROLES = {
    "bass", "rhythm", "harmony", "drums", "strings", "brass",
    "percussion", "lead",
}
PITCHED_ROLES = BAND_ROLES - {"drums", "percussion"}


def _rounded(value: float, places: int = 4) -> float:
    return round(float(value), places)


def measure(render: dict, bars: int, bar_len: float) -> dict[str, float | int]:
    """The five squareness numbers for one render."""
    parts = render.get("parts", {})

    # repetition: rhythm patterns per part, counted across non-empty bars
    total_bars = 0
    repeated_bars = 0
    parts_with_bars = 0
    for role, notes in parts.items():
        if role not in BAND_ROLES:
            continue
        by_bar: dict[int, list[tuple[float, float]]] = {}
        for _pitch, start, dur, _velocity in notes:
            bar = int((start + 1e-6) // bar_len)
            # quantise to sixteenths: human timing must not hide a repeated bar
            onset = round((start - bar * bar_len) * 4) / 4
            length = max(0.25, round(dur * 4) / 4)
            by_bar.setdefault(bar, []).append((onset, length))
        patterns = [tuple(sorted(by_bar[bar])) for bar in sorted(by_bar)]
        if not patterns:
            continue
        parts_with_bars += 1
        total_bars += len(patterns)
        repeated_bars += len(patterns) - len(set(patterns))
    repeats = total_bars - parts_with_bars
    repetition = repeated_bars / repeats if repeats else 0.0

    # syncopation: off-beatness of each band onset
    offbeats = []
    for role, notes in parts.items():
        if role not in BAND_ROLES:
            continue
        for _pitch, start, _dur, _velocity in notes:
            fraction = start - math.floor(start + 1e-6)
            if min(fraction, 1.0 - fraction) < 0.05:
                offbeats.append(0.0)
            elif abs(fraction - 0.5) < 0.05:
                offbeats.append(1.0)
            else:
                offbeats.append(0.5)
    syncopation = statistics.fmean(offbeats) if offbeats else 0.0

    # density contour: coefficient of variation of band notes per bar
    per_bar = [0] * max(1, bars)
    for role, notes in parts.items():
        if role not in BAND_ROLES:
            continue
        for _pitch, start, _dur, _velocity in notes:
            bar = min(len(per_bar) - 1, max(0, int((start + 1e-6) // bar_len)))
            per_bar[bar] += 1
    mean_density = statistics.fmean(per_bar)
    density_contour = (
        statistics.pstdev(per_bar) / mean_density if mean_density else 0.0)

    # register contour: stdev of the mean pitch of each bar's pitched notes
    bar_pitches: list[list[float]] = [[] for _ in range(max(1, bars))]
    for role, notes in parts.items():
        if role not in PITCHED_ROLES:
            continue
        for pitch, start, _dur, _velocity in notes:
            bar = min(len(bar_pitches) - 1, max(0, int((start + 1e-6) // bar_len)))
            bar_pitches[bar].append(float(pitch))
    means = [statistics.fmean(pitches) for pitches in bar_pitches if pitches]
    register_contour = statistics.pstdev(means) if len(means) > 1 else 0.0

    # distinct fills: different drum patterns in each phrase's last bar
    fill_bars = list(range(3, bars, 4)) or ([bars - 1] if bars else [])
    fills = []
    drums = parts.get("drums", [])
    for bar in fill_bars:
        start_beat = bar * bar_len
        pattern = tuple(sorted(
            (round((start - start_beat) * 4) / 4,
             max(0.25, round(dur * 4) / 4), pitch)
            for pitch, start, dur, _velocity in drums
            if start_beat - 1e-6 <= start < start_beat + bar_len - 1e-6
        ))
        if pattern:
            fills.append(pattern)
    distinct_fills = len(set(fills))

    return {
        "repetition": _rounded(repetition),
        "syncopation": _rounded(syncopation),
        "density_contour": _rounded(density_contour),
        "register_contour": _rounded(register_contour),
        "distinct_fills": distinct_fills,
    }


def render_of_band(played) -> dict:
    """A plain render view of a band.Band, matching bench/listen.py's shape."""
    return {
        "line": [[n.pitch, n.start, n.dur, n.velocity] for n in played.line],
        "parts": {
            role: [[n.pitch, n.start, n.dur, n.velocity]
                   for n in item.part.notes]
            for role, item in played.parts.items()
        },
    }


def measure_band(played, bars: int, bar_len: float) -> dict[str, float | int]:
    """Convenience wrapper for a band.Band returned by band.arrange_band."""
    return measure(render_of_band(played), bars, bar_len)


def selected_lines(names: list[str] | None):
    if not names:
        return list(LINES)
    known = {line.name for line in LINES}
    unknown = [name for name in names if name not in known]
    if unknown:
        raise ValueError("unknown line(s): " + ", ".join(unknown))
    wanted = set(names)
    return [line for line in LINES if line.name in wanted]


def measure_refs(refs: list[str], lines, scratch: Path) -> dict[str, dict]:
    """Render and measure every requested folder/git ref for the chosen lines."""
    specs = [listen.line_spec(line) for line in lines]
    results: dict[str, dict] = {}
    for ref in refs:
        root = listen._extract_ref(ref, scratch / f"ref-{len(results)}")
        rendered = listen.render_lines(root, specs)
        results[ref] = {
            line.name: measure(rendered[line.name], line.bars, line.bar_len)
            for line in lines
        }
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="squareness numbers for the bench lines, per render")
    parser.add_argument("refs", nargs="*", default=["."],
                        help="folders or git refs to render (default: current tree)")
    parser.add_argument("--line", action="append", default=None,
                        help="only this line (repeatable; default all twenty)")
    parser.add_argument("--out", default=None,
                        help="write the metrics as JSON to this file")
    parser.add_argument("--json", action="store_true",
                        help="print the metrics as JSON instead of a table")
    args = parser.parse_args(argv)

    refs = args.refs or ["."]
    try:
        lines = selected_lines(args.line)
    except ValueError as exc:
        print(f"squareness: {exc}")
        return 2

    try:
        with tempfile.TemporaryDirectory(prefix="humppa-square-") as scratch:
            results = measure_refs(refs, lines, Path(scratch))
    except (ValueError, RuntimeError) as exc:
        print(f"squareness: {exc}")
        return 1

    if args.out:
        Path(args.out).write_text(json.dumps(results, indent=2) + "\n")
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    print(f"{'line':20} {'ref':14} {'rep':>5} {'sync':>5} {'dens':>5} "
          f"{'reg':>5} {'fills':>5}")
    for ref in refs:
        for line in lines:
            m = results[ref][line.name]
            print(f"{line.name:20} {ref:14} {m['repetition']:5.2f} "
                  f"{m['syncopation']:5.2f} {m['density_contour']:5.2f} "
                  f"{m['register_contour']:5.2f} {m['distinct_fills']:5d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
