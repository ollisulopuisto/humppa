"""The not-competing check.

Runs on the finished arrangement and knows nothing about how it was made.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import fretboard as fb
from .plan import Plan

RULES = {
    "band": "a note outside its register band",
    "unison": "two instruments on almost the same pitch at the same time",
    "density": "more than three pitched instruments attacking on one sixteenth",
    "mud": "two instruments attacking below A2 together",
    "line": "an instrument crowding the sung line",
    "lane": "guitar and keys both attacking on the same off-beat",
}


@dataclass
class Finding:
    rule: str
    bar: int
    beat: float
    detail: str

    def render(self) -> str:
        return (f"bar {self.bar + 1} beat {self.beat:g}: {self.detail}")


def _slot(beat: float) -> int:
    return int(round(beat / 0.25))


def check(plan: Plan, parts: dict[str, list[fb.Note]]) -> list[Finding]:
    findings: list[Finding] = []
    pitched = {k: v for k, v in parts.items() if k != "drums"}

    for name, notes in pitched.items():
        for n in notes:
            if name == "line":
                continue
            if not plan.in_band(name, n.pitch):
                findings.append(Finding("band", int(n.start // plan.bar_len),
                                        n.start % plan.bar_len,
                                        f"{name} plays {fb.pitch_name(n.pitch)}, "
                                        f"outside its band {plan.bands[name]}"))

    names = [k for k in pitched if k not in ("line", "existing")]
    # Each part is walked in time order, and the second part of a pair only from
    # the first note that can still be sounding: comparing every note of one
    # part with every note of the other was quadratic in the length of the band.
    starts: dict[str, list[float]] = {}
    longest: dict[str, float] = {}
    for name in names:
        starts[name] = [n.start for n in pitched[name]]
        longest[name] = max((n.dur for n in pitched[name]), default=0.0)
    for i, a_name in enumerate(names):
        for b_name in [n for n in names[i + 1:] if not (a_name == "line" and n == "existing")]:
            b_notes = pitched[b_name]
            b_starts = starts[b_name]
            earliest = b_starts[0] - longest[b_name] if b_starts else 0.0
            low = 0
            for a in pitched[a_name]:
                while low < len(b_starts) and b_starts[low] < a.start - longest[b_name]:
                    low += 1
                for index in range(low, len(b_notes)):
                    b = b_notes[index]
                    if b.start >= a.end:
                        break
                    if a.start >= b.end:
                        continue
                    gap = abs(a.pitch - b.pitch)
                    if 1 <= gap <= 2:
                        findings.append(Finding(
                            "unison", int(a.start // plan.bar_len),
                            a.start % plan.bar_len,
                            f"{a_name} {fb.pitch_name(a.pitch)} and {b_name} "
                            f"{fb.pitch_name(b.pitch)} sit {gap} semitone(s) apart"))

    attacks: dict[int, dict[str, list[fb.Note]]] = {}
    for name, notes in pitched.items():
        for n in notes:
            attacks.setdefault(_slot(n.start), {}).setdefault(name, []).append(n)

    for slot, by_instrument in attacks.items():
        hitting = [k for k in by_instrument if k != "line"]
        if len(hitting) > 3:
            findings.append(Finding("density", int((slot * 0.25) // plan.bar_len),
                                    slot * 0.25 % plan.bar_len,
                                    f"{len(hitting)} instruments attack together: "
                                    + ", ".join(hitting)))
        low = [k for k in hitting if min(n.pitch for n in by_instrument[k]) < 45]
        if len(low) > 1:
            findings.append(Finding("mud", int((slot * 0.25) // plan.bar_len),
                                    slot * 0.25 % plan.bar_len,
                                    f"{' and '.join(low)} both attack below A2"))

    line = pitched.get("line", [])
    for n in line:
        slot = _slot(n.start)
        for name in names:
            for other in attacks.get(slot, {}).get(name, []):
                if other.pitch >= 55 and abs(other.pitch - n.pitch) <= 2:
                    findings.append(Finding(
                        "line", int(n.start // plan.bar_len), n.start % plan.bar_len,
                        f"{name} plays {fb.pitch_name(other.pitch)} as the line sings "
                        f"{fb.pitch_name(n.pitch)}"))

    for slot in sorted(attacks):
        guitar = [n for n in attacks[slot].get("guitar", []) if n.dur <= 1.0]
        keys = [n for n in attacks[slot].get("keys", []) if n.dur <= 1.0]
        if guitar and keys and slot % 16 != 0:
            findings.append(Finding("lane", int((slot * 0.25) // plan.bar_len),
                                    slot * 0.25 % plan.bar_len,
                                    "guitar and keys both play a short note here"))

    return findings
