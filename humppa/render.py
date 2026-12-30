"""Pictures and a plan sheet."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from . import fretboard as fb
from .harmony import PC_NAMES
from .plan import Plan

LANES = [("line", "YOUR LINE", 2.2), ("bass", "BASS", 1.5),
         ("guitar", "GUITAR", 1.5), ("keys", "KEYS", 1.5), ("drums", "DRUMS", 1.3)]
DRUM_NAMES = {36: "kick", 38: "snare", 42: "hat", 46: "open hat", 49: "crash",
              43: "floor", 45: "tom", 47: "tom", 50: "tom"}


def piano_roll(plan: Plan, parts: dict[str, list[fb.Note]], path: str,
               line_label: str = "your line") -> None:
    bars = plan.bars
    fig, axes = plt.subplots(len(LANES), 1, figsize=(15, 9.5), sharex=True,
                             gridspec_kw={"height_ratios": [h for _, _, h in LANES]})
    fig.patch.set_facecolor("#111111")

    for index, (name, title, _) in enumerate(LANES):
        ax = axes[index]
        ax.set_facecolor("#151515")
        notes = parts.get(name, [])
        for bar in range(bars):
            if bar % 2 == 0:
                ax.add_patch(Rectangle((bar * plan.bar_len, 0), plan.bar_len, 200,
                                       color="#ffffff", alpha=0.03, lw=0))
            section = plan.section_of(bar)
            ax.text(bar * plan.bar_len + 0.08, 0.93, plan.chords[bar].name(),
                    transform=ax.get_xaxis_transform(), color="#8ad6c0",
                    fontsize=8, va="top")
            if bar == section.start_bar:
                ax.text(bar * plan.bar_len + 0.08, 0.02, section.name,
                        transform=ax.get_xaxis_transform(), color="#e0b060",
                        fontsize=9, va="bottom", weight="bold")
        if name == "drums":
            ys = {36: 1, 38: 3, 42: 5, 46: 5.5, 49: 6, 43: 2, 45: 2.5, 47: 2.8, 50: 3.1}
            for n in notes:
                y = ys.get(n.pitch, 4)
                ax.add_patch(Rectangle((n.start, y - 0.18), max(0.12, n.dur), 0.36,
                                       color="#d0d0d0", alpha=0.85, lw=0))
            ax.set_ylim(0.4, 6.6)
            ax.set_yticks([])
        else:
            for n in notes:
                if name == "line":
                    colour, alpha = "#7fb2ff", 0.95
                elif n.source == "llm":
                    colour, alpha = "#ff9f6b", 1.0
                elif n.role in ("flourish",):
                    colour, alpha = "#ffd166", 1.0
                elif name == "guitar":
                    colour, alpha = "#c58bff", 0.9
                elif name == "keys":
                    colour, alpha = "#6bd1a0", 0.85
                else:
                    colour, alpha = "#8ad6c0", 0.95
                ax.add_patch(Rectangle((n.start, n.pitch - 0.35), max(0.08, n.dur), 0.7,
                                       color=colour, alpha=alpha, lw=0))
                if name == "bass" and n.role == "flourish":
                    ax.text(n.start + 0.06, n.pitch + 0.55,
                            f"{fb.BASS.names[n.string]}{n.fret} f{n.finger}",
                            fontsize=6.5, color="#ffd166", va="bottom")
            lo, hi = plan.bands.get(name, (40, 80))
            ax.set_ylim(lo - 2, hi + (6 if name == "bass" else 2))
            ax.set_yticks(range(lo - (lo % 12), hi + 1, 12))
            ax.set_yticklabels([fb.pitch_name(p) for p in range(lo - (lo % 12), hi + 1, 12)],
                               color="#777777", fontsize=7)
        ax.set_xlim(0, bars * plan.bar_len)
        label = title if name != "bass" else "BASS\nyellow: string, fret, finger"
        ax.set_ylabel(label, color="#cccccc", fontsize=8 if name == "bass" else 9,
                      rotation=0, ha="right", va="center", labelpad=34)
        ax.tick_params(axis="x", colors="#777777", labelsize=7)
        for spine in ax.spines.values():
            spine.set_color("#333333")
        ax.grid(axis="x", color="#262626", lw=0.6)

    axes[-1].set_xticks([b * plan.bar_len for b in range(bars + 1)])
    axes[-1].set_xticklabels([str(b + 1) for b in range(bars + 1)], color="#777777")
    axes[-1].set_xlabel("bar", color="#777777", fontsize=8)
    fig.suptitle(f"band arranger — {plan.bpm:g} bpm, {PC_NAMES[plan.tonic]} "
                 f"{plan.mode}, {bars} bars", color="#eeeeee", fontsize=12, y=0.995)
    fig.tight_layout(rect=(0.02, 0.01, 1, 0.97))
    fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def ascii_tab(notes, bars: int, bar_len: float, board) -> str:
    """Four strings, fret numbers, one line per bar. Print it and play it."""
    blocks = []
    for start in range(0, bars, 4):
        rows = []
        for string in reversed(range(len(board.tuning))):
            row = ""
            for bar in range(start, min(start + 4, bars)):
                cells = ["--"] * 16
                for n in notes:
                    if n.string != string:
                        continue
                    if not (bar * bar_len - 1e-6 <= n.start < (bar + 1) * bar_len - 1e-6):
                        continue
                    slot = int(round((n.start - bar * bar_len) / (bar_len / 16)))
                    cells[min(15, max(0, slot))] = str(n.fret).rjust(2)
                row += "|" + "".join(cells)
            rows.append(f"{board.names[string]:>2} {row}|")
        blocks.append("\n".join(rows))
    return "\n\n".join(blocks)


def plan_sheet(plan: Plan, path: str, validation: dict[str, list[str]],
               findings, llm_note: str, line_label: str) -> None:
    lines = ["# Arrangement plan", ""]
    lines.append(f"- {plan.bpm:g} bpm, {plan.bar_len:g}/4, {plan.bars} bars, "
                 f"key {PC_NAMES[plan.tonic]} {plan.mode}")
    lines.append(f"- line: {line_label}")
    lines.append(f"- arranger: {llm_note}")
    lines.append("")
    lines.append("## Sections")
    lines.append("")
    lines.append("| section | bars | energy | rhythm driver | texture |")
    lines.append("| --- | --- | --- | --- | --- |")
    for s in plan.sections:
        texture = "keys" if s.driver == "guitar" else "guitar"
        lines.append(f"| {s.name} | {s.start_bar + 1}-{s.end_bar} | {s.energy:.2f} "
                     f"| {s.driver} | {texture} |")
    lines.append("")
    lines.append("## Chords")
    lines.append("")
    lines.append("| bar | chord | section |")
    lines.append("| --- | --- | --- |")
    for bar in range(plan.bars):
        lines.append(f"| {bar + 1} | {plan.chords[bar].name()} | "
                     f"{plan.section_of(bar).name} |")
    lines.append("")
    if plan.decisions:
        lines.append("## Decisions")
        lines.append("")
        for item in plan.decisions:
            lines.append(f"- {item}")
        lines.append("")
    lines.append("## Playability")
    lines.append("")
    for instrument, problems in validation.items():
        if problems:
            lines.append(f"- {instrument}: {len(problems)} problem(s)")
            for p in problems[:12]:
                lines.append(f"  - {p}")
        else:
            lines.append(f"- {instrument}: every note playable, checked from scratch")
    lines.append("")
    lines.append("## Not competing")
    lines.append("")
    if findings:
        for f in findings[:40]:
            lines.append(f"- {f.rule}: {f.render()}")
    else:
        lines.append("- no clashes found")
    lines.append("")
    with open(path, "w") as handle:
        handle.write("\n".join(lines))
