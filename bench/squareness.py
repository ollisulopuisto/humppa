"""Numbers that catch a square band, for every render of the bench lines.

What each number means is in `humppa/squareness.py`, which works them out.

    python3 bench/squareness.py
    python3 bench/squareness.py . origin/main
    python3 bench/squareness.py origin/main --out bench/baseline.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import listen
from lines import LINES

from humppa.squareness import measure, measure_band, render_of_band

__all__ = ["main", "measure", "measure_band", "render_of_band"]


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
