"""Pictures and a plan sheet.

The plan sheet is plain text and needs nothing. The piano roll needs
matplotlib, so it is imported where the picture is drawn rather than at the top
of the module: arranging a MIDI file must work on a machine that has only
Python, and the README says so.
"""
from __future__ import annotations

from . import fretboard as fb
from .harmony import PC_NAMES
from .plan import Plan

# Every text colour and the background it is drawn on, in one place so the
# contrast can be checked (tests/test_render.py holds each pair to the WCAG AA
# ratio for small text). A figure nobody can read is not a figure.
INK = {
    "title": ("#eeeeee", "#111111"),
    "lane label": ("#cccccc", "#151515"),
    "bar number": ("#8a8a8a", "#151515"),
    "axis label": ("#8a8a8a", "#151515"),
    "chord": ("#8ad6c0", "#151515"),
    "section": ("#e0b060", "#151515"),
    "fingering": ("#ffd166", "#151515"),
}
PAPER = "#151515"
FIGURE_PAPER = "#111111"


def _one_line(text: str, limit: int = 240) -> str:
    """Text from outside the arranger, made safe to put in a document.

    A model's answer is free text: a newline turns one bullet into two and a
    paragraph into a wall, and a pipe would add a column if this ever lands in a
    table. One line, collapsed whitespace, cut to a length a reader will read.
    """
    flat = " ".join(str(text).split())
    flat = flat.replace("|", "/")
    if len(flat) <= limit:
        return flat
    return flat[:limit - 1].rstrip() + "\u2026"


def _channel(value: int) -> float:
    return value / 255.0


def _luminance(colour: str) -> float:
    """WCAG relative luminance of an #rrggbb colour."""
    red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    parts = []
    for raw in (red, green, blue):
        value = _channel(raw)
        parts.append(value / 12.92 if value <= 0.03928
                     else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast_ratio(ink: str, paper: str) -> float:
    """How many times lighter the ink is than the paper, 1 to 21."""
    a, b = _luminance(ink), _luminance(paper)
    light, dark = max(a, b), min(a, b)
    return (light + 0.05) / (dark + 0.05)


LANES = [("line", "YOUR LINE", 2.2), ("bass", "BASS", 1.5),
         ("guitar", "GUITAR", 1.5), ("keys", "KEYS", 1.5), ("drums", "DRUMS", 1.3)]
DRUM_NAMES = {36: "kick", 38: "snare", 42: "hat", 46: "open hat", 49: "crash",
              43: "floor", 45: "tom", 47: "tom", 50: "tom"}
# One row per drum, bottom up, so the lane is a map of the kit rather than dots
# at heights nobody can name. The toms share a row: they are the same drum in
# different sizes and a reader only needs to know a tom was hit.
DRUM_ROWS = [("kick", (36,)), ("snare", (38,)), ("floor", (43,)),
             ("tom", (45, 47, 50)), ("hat", (42,)), ("open hat", (46,)),
             ("crash", (49,)), ("ride", (51,))]
DRUM_ROW_OF = {pitch: row for row, (_, pitches) in enumerate(DRUM_ROWS, start=1)
               for pitch in pitches}


def piano_roll(plan: Plan, parts: dict[str, list[fb.Note]], path: str,
               line_label: str = "your line"):
    """Draw the piano roll to `path` and hand back the figure."""
    import matplotlib as mpl
    mpl.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    bars = plan.bars
    fig, axes = plt.subplots(len(LANES), 1, figsize=(15, 10.5), sharex=True,
                             gridspec_kw={"height_ratios": [h for _, _, h in LANES],
                                          "hspace": 0.34})
    fig.patch.set_facecolor(FIGURE_PAPER)

    for index, (name, title, _) in enumerate(LANES):
        ax = axes[index]
        ax.set_facecolor(PAPER)
        notes = parts.get(name, [])
        for bar in range(bars):
            if bar % 2 == 0:
                ax.add_patch(Rectangle((bar * plan.bar_len, 0), plan.bar_len, 200,
                                       color="#ffffff", alpha=0.03, lw=0))
            # above the axes, not inside them: a chord name drawn inside the
            # lane lands on whatever the part plays in its top register
            label = ax.text(bar * plan.bar_len + 0.08, 1.01, plan.chords[bar].name(),
                            transform=ax.get_xaxis_transform(), color=INK["chord"][0],
                            fontsize=8, va="bottom", clip_on=False)
            label.set_gid("chord")
        if name == "drums":
            for n in notes:
                y = DRUM_ROW_OF.get(n.pitch, 4)
                patch = Rectangle((n.start, y - 0.18), max(0.12, n.dur), 0.36,
                                  color="#d0d0d0", alpha=0.85, lw=0)
                patch.set_gid("note")
                ax.add_patch(patch)
            ax.set_ylim(0.4, len(DRUM_ROWS) + 0.6)
            ax.set_yticks(range(1, len(DRUM_ROWS) + 1))
            ax.set_yticklabels([label for label, _ in DRUM_ROWS],
                               color=INK["bar number"][0], fontsize=7)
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
                patch = Rectangle((n.start, n.pitch - 0.35), max(0.08, n.dur), 0.7,
                                  color=colour, alpha=alpha, lw=0)
                patch.set_gid("note")
                ax.add_patch(patch)
                if name == "bass" and n.role == "flourish":
                    ax.text(n.start + 0.06, n.pitch + 0.55,
                            f"{fb.BASS.names[n.string]}{n.fret} f{n.finger}",
                            fontsize=6.5, color=INK["fingering"][0], va="bottom")
            lo, hi = plan.bands.get(name, (40, 80))
            ax.set_ylim(lo - 2, hi + (6 if name == "bass" else 2))
            ax.set_yticks(range(lo - (lo % 12), hi + 1, 12))
            ax.set_yticklabels([fb.pitch_name(p) for p in range(lo - (lo % 12), hi + 1, 12)],
                               color=INK["bar number"][0], fontsize=7)
        ax.set_xlim(0, bars * plan.bar_len)
        label = title if name != "bass" else "BASS\nyellow = string, fret"
        ax.set_ylabel(label, color=INK["lane label"][0],
                      fontsize=8 if name == "bass" else 9,
                      rotation=0, ha="right", va="center", labelpad=34)
        ax.tick_params(axis="x", colors=INK["bar number"][0], labelsize=7)
        for spine in ax.spines.values():
            spine.set_color("#333333")
        ax.grid(axis="x", color="#262626", lw=0.6)

    # Section names get a strip of their own above the top lane, the way a bar
    # ruler does: inside a lane they sat on the lowest notes (the kick row, the
    # bottom of the bass) and were cut off by the lane's own edge.
    top = axes[0]
    for section in plan.sections:
        left = section.start_bar * plan.bar_len
        right = min(bars, section.end_bar) * plan.bar_len
        name = top.text(left + 0.08, 1.115, section.name,
                        transform=top.get_xaxis_transform(),
                        color=INK["section"][0], fontsize=9, va="bottom",
                        weight="bold", clip_on=False)
        name.set_gid("section")
        rule = top.plot([left, right], [1.10, 1.10],
                        transform=top.get_xaxis_transform(),
                        color=INK["section"][0], lw=0.8, alpha=0.55,
                        clip_on=False, solid_capstyle="butt")[0]
        rule.set_gid("section rule")

    axes[-1].set_xticks([b * plan.bar_len for b in range(bars + 1)])
    axes[-1].set_xticklabels([str(b + 1) for b in range(bars + 1)],
                             color=INK["bar number"][0])
    axes[-1].set_xlabel("bar", color=INK["axis label"][0], fontsize=8)
    fig.suptitle(f"band arranger — {plan.bpm:g} bpm, {PC_NAMES[plan.tonic]} "
                 f"{plan.mode}, {bars} bars", color=INK["title"][0], fontsize=12,
                 y=0.995)
    # not tight_layout: the chord names sit above their axes, and tight_layout
    # would pull the lanes back together and drop them onto the notes again
    fig.subplots_adjust(left=0.145, right=0.99, top=0.945, bottom=0.055, hspace=0.34)
    fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
    # the caller owns the figure from here: the render tests measure the labels
    # on it, which needs the canvas a closed figure no longer has
    return fig


def ascii_tab(notes, bars: int, bar_len: float, board) -> str:
    """Four strings, fret numbers, one line per bar. Print it and play it."""
    blocks = []
    for start in range(0, bars, 4):
        system = list(range(start, min(start + 4, bars)))
        # a ruler over each system: a tab with no bar numbers does not say where
        # you are, and the numbers line up with the bar lines below them
        rows = ["   " + "".join(f"|{bar + 1:<32}" for bar in system) + "|"]
        for string in reversed(range(len(board.tuning))):
            row = ""
            for bar in system:
                cells = ["--"] * 16
                for n in notes:
                    if n.string != string:
                        continue
                    if not (bar * bar_len - 1e-6 <= n.start < (bar + 1) * bar_len - 1e-6):
                        continue
                    slot = round((n.start - bar * bar_len) / (bar_len / 16))
                    cells[min(15, max(0, slot))] = str(n.fret).rjust(2)
                row += "|" + "".join(cells)
            rows.append(f"{board.names[string]:>2} {row}|")
        blocks.append("\n".join(rows))
    return "\n\n".join(blocks)


def plan_sheet(plan: Plan, path: str, validation: dict[str, list[str]],
               findings, llm_note: str, line_label: str) -> None:
    lines = ["# Arrangement plan", ""]
    metre = (f"{plan.signature[0]}/{plan.signature[1]}" if plan.signature
             else f"{plan.bar_len:g}/4")
    lines.append(f"- {plan.bpm:g} bpm, {metre}, {plan.bars} bars, "
                 f"key {PC_NAMES[plan.tonic]} {plan.mode}")
    lines.append(f"- line: {line_label}")
    lines.append(f"- arranger: {llm_note}")
    lines.append("")
    lines.append("## Sections")
    lines.append("")
    lines.append("| section | state | bars | energy | rhythm driver | texture | fill |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for s in plan.sections:
        texture = "keys" if s.driver == "guitar" else "guitar"
        fill = "last bar" if s.fill else "-"
        lines.append(f"| {s.name} | {s.state} | {s.start_bar + 1}-{s.end_bar} "
                     f"| {s.energy:.2f} | {s.driver} | {texture} | {fill} |")
    lines.append("")
    lines.append("## Chords")
    lines.append("")
    lines.append("| bar | chord | section |")
    lines.append("| --- | --- | --- |")
    lines.extend(f"| {bar + 1} | {plan.chords[bar].name()} | "
                 f"{plan.section_of(bar).name} |"
                 for bar in range(plan.bars))
    lines.append("")
    whys = plan.whys()
    if whys:
        lines.append("## Why")
        lines.append("")
        lines.append("Every decision the arranger made, with the reason the rule "
                     "that made it had. `rules` means no model was involved in it.")
        lines.append("")
        lines.append("| where | what | why | decided by |")
        lines.append("| --- | --- | --- | --- |")
        for decision in whys:
            where, choice, why, source = decision.row()
            lines.append(f"| {_one_line(where)} | {_one_line(choice)} | "
                         f"{_one_line(why) or '-'} | {_one_line(source)} |")
        lines.append("")
    notes = [d.render() for d in plan.decisions if d.kind == "note"]
    if notes:
        lines.append("## Notes")
        lines.append("")
        lines.extend(f"- {_one_line(item)}" for item in notes)
        lines.append("")
    lines.append("## Playability")
    lines.append("")
    for instrument, problems in validation.items():
        if problems:
            lines.append(f"- {instrument}: {len(problems)} problem(s)")
            lines.extend(f"  - {p}" for p in problems[:12])
        else:
            lines.append(f"- {instrument}: every note playable, checked from scratch")
    lines.append("")
    lines.append("## Not competing")
    lines.append("")
    if findings:
        lines.extend(f"- {f.rule}: {f.render()}" for f in findings[:40])
    else:
        lines.append("- no clashes found")
    lines.append("")
    with open(path, "w") as handle:
        handle.write("\n".join(lines))
