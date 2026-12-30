"""The form: what part of the song each bar belongs to.

Four-bar blocks with an energy number are a grid, not a form. A band playing a
grid loops identically; a band playing a form knows it is in the intro, that
this is the second time round the main, that the last bar of the phrase is
where the fill goes, and that the end of the piece is the end.

The form here is read from the line the user played, not imposed on it:

- each bar becomes a sixteen-step onset vector
- a bar's novelty is how far it sits from the bars around it (the L1
  dissimilarity weighted by a Hann window, as Dahale et al. use to find where a
  drummer would put a fill, ISMIR 2022)
- bars that peak in novelty, and multiples of the phrase length, end a phrase
- phrases with the same content get the same letter, so a repeat is a repeat
- the states follow: a sparse opening is an intro, a phrase where the line drops
  out is a break, the last phrase is the ending, and the last bar of a phrase
  that another phrase follows is where the fill goes

Everything here is arithmetic over the line. No model, no training, no
dependency.
"""
from __future__ import annotations

from dataclasses import dataclass

STEPS = 16               # onset vector resolution: sixteenths in a 4/4 bar
CONTEXT = 2              # bars either side a bar is compared with
SAME = 0.90              # how alike two phrases must be to share a letter


@dataclass(frozen=True)
class Phrase:
    start_bar: int
    bars: int
    label: str
    density: float

    @property
    def end_bar(self) -> int:
        return self.start_bar + self.bars


def bar_vectors(line, bars: int, bar_len: float) -> list[list[float]]:
    """One sixteenth-resolution onset vector per bar, velocities as weights."""
    vectors = [[0.0] * STEPS for _ in range(bars)]
    step = bar_len / STEPS
    for note in line:
        if note.start < 0:
            continue
        bar = int(note.start // bar_len)
        if not 0 <= bar < bars:
            continue
        index = round((note.start - bar * bar_len) / step)
        vectors[bar][min(STEPS - 1, max(0, index))] += note.velocity / 127.0
    return vectors


def _distance(a: list[float], b: list[float]) -> float:
    """L1 dissimilarity, normalised by the size of the two bars."""
    total = sum(a) + sum(b)
    if total <= 0:
        return 0.0
    return sum(abs(x - y) for x, y in zip(a, b, strict=False)) / total


def _hann(index: int, width: int) -> float:
    """Weight of a context bar at `index` steps away, 0 at the edge."""
    if width <= 1:
        return 1.0
    import math
    return 0.5 * (1.0 + math.cos(math.pi * index / (width + 1)))


def novelty(vectors: list[list[float]], context: int = CONTEXT) -> list[float]:
    """How far each bar sits from its neighbours, 0 when it repeats them."""
    bars = len(vectors)
    out = [0.0] * bars
    for bar in range(bars):
        total = 0.0
        weight = 0.0
        for offset in range(1, context + 1):
            for other in (bar - offset, bar + offset):
                if not 0 <= other < bars:
                    continue
                k = _hann(offset, context)
                total += k * _distance(vectors[bar], vectors[other])
                weight += k
        out[bar] = total / weight if weight else 0.0
    return out


PEAK = 1.25              # how far above its neighbours a peak has to stand
FLOOR = 0.10             # and how far above nothing it has to stand at all


def boundaries(novelty_values: list[float], bars: int, phrase: int = 4) -> list[int]:
    """Where one phrase ends and the next begins, always including 0 and bars.

    The phrase-length grid is the base, and a bar that departs from its
    neighbours by enough to stand out on its own ends a phrase too. Without the
    ratio a bar that merely stops a little longer than the ones around it
    becomes a boundary, which turns a four-bar phrase into a three and a five.
    """
    cuts = {0, bars}
    for bar in range(phrase, bars, phrase):
        cuts.add(bar)
    for bar in range(1, bars - 1):
        here = novelty_values[bar]
        if here < FLOOR:
            continue
        if here > PEAK * max(novelty_values[bar - 1], novelty_values[bar + 1]):
            # the bar that departs is the last bar of the phrase, not the first
            # of the next one: it is where the fill goes
            cuts.add(bar + 1)
    ordered = sorted(cuts)
    # a phrase of one bar is a stutter, not a phrase: fold it into its neighbour
    merged: list[int] = [ordered[0]]
    for cut in ordered[1:]:
        if cut - merged[-1] < 2 and cut != bars:
            continue
        merged.append(cut)
    if merged[-1] != bars:
        merged[-1] = bars
    if len(merged) > 2 and merged[-1] - merged[-2] < 2:
        # a one-bar phrase at the end is the tail of the phrase before it
        del merged[-2]
    return merged


def _similarity(a: list[float], b: list[float]) -> float:
    total = sum(a) + sum(b)
    if total <= 0:
        return 1.0
    return 1.0 - sum(abs(x - y) for x, y in zip(a, b, strict=False)) / total


def _phrase_vector(vectors: list[list[float]], start: int, bars: int) -> list[float]:
    """A phrase as one vector: its bars added up, so length does not matter."""
    out = [0.0] * STEPS
    for bar in range(start, min(start + bars, len(vectors))):
        for index, value in enumerate(vectors[bar]):
            out[index] += value / max(1, bars)
    return out


def label_for(index: int) -> str:
    """A, B, ... Z, then A2, B2, ... so a long form never runs out of letters."""
    return chr(ord("A") + index % 26) + ("" if index < 26 else str(index // 26 + 1))


def phrases(line, bars: int, bar_len: float, phrase: int = 4) -> list[Phrase]:
    vectors = bar_vectors(line, bars, bar_len)
    cuts = boundaries(novelty(vectors), bars, phrase)
    letter = label_for
    known: list[list[float]] = []
    out: list[Phrase] = []
    for index in range(len(cuts) - 1):
        start, end = cuts[index], cuts[index + 1]
        span = end - start
        vector = _phrase_vector(vectors, start, span)
        density = sum(sum(v) for v in vectors[start:end]) / max(1, span)
        label = None
        for position, earlier in enumerate(known):
            if _similarity(vector, earlier) >= SAME:
                label = letter(position)
                break
        if label is None:
            known.append(vector)
            label = letter(len(known) - 1)
        out.append(Phrase(start_bar=start, bars=span, label=label, density=density))
    return out


@dataclass(frozen=True)
class FormState:
    """One section of the form, with what it means for the band."""

    label: str          # A, B, C: which material this is
    state: str          # intro | main | break | ending
    start_bar: int
    bars: int
    energy: float
    fill: bool          # the last bar is where the fill goes
    why: str

    @property
    def end_bar(self) -> int:
        return self.start_bar + self.bars


def build_form(line, bars: int, bar_len: float, phrase: int = 4) -> list[FormState]:
    """The states of the arrangement, in order, covering every bar once."""
    found = phrases(line, bars, bar_len, phrase)
    if not found:
        return [FormState("A", "main", 0, bars, 0.45, False,
                          "the line is too short to have a form")]
    # A bar the line stops in is not a bar with fewer notes: a phrase can end on
    # one long note and that is a held note, not a silence. What a break needs is
    # air, so the measure is how much of the bar nothing is sounding through.
    spans_by_bar: list[list[tuple[float, float]]] = [[] for _ in range(bars)]
    if bar_len > 0:
        for n in line:
            if n.dur <= 0:
                continue
            first_bar = max(0, int(n.start // bar_len))
            last_bar = min(bars - 1, int((n.start + n.dur - 1e-9) // bar_len))
            for bar in range(first_bar, last_bar + 1):
                left, right = bar * bar_len, (bar + 1) * bar_len
                if n.start < right and n.start + n.dur > left:
                    spans_by_bar[bar].append(
                        (max(left, n.start), min(right, n.start + n.dur)))
    silent = []
    for bar in range(bars):
        left = bar * bar_len
        covered = 0.0
        reach = left
        for start, end in sorted(spans_by_bar[bar]):
            if end <= reach:
                continue
            covered += end - max(start, reach)
            reach = max(reach, end)
        silent.append(1.0 - covered / bar_len if bar_len else 0.0)
    quiet = {bar for bar in range(bars) if silent[bar] > 0.5}
    phrase_densities = sorted(p.density for p in found)
    median_phrase = phrase_densities[len(phrase_densities) // 2]
    states: list[FormState] = []
    for index, part in enumerate(found):
        last = index == len(found) - 1
        first = index == 0
        state = "main"
        energy = 0.45 if index == 0 else (0.85 if index % 2 else 0.6)
        base_why = (f"phrase {part.label} of {part.bars} bars, "
                    f"{'the first' if first else 'number ' + str(index + 1)}")
        if first and len(found) > 1 and part.density < 0.6 * median_phrase:
            state = "intro"
            energy = 0.4
            base_why = ("the line is sparser here than it is later, so the band "
                        "opens without the full arrangement")
        elif last and len(found) >= 2:
            state = "ending"
            base_why = ("the last phrase of the piece, so nothing builds out of it: "
                        "no fill on its last bar")
        fill = (not last) and part.bars >= 2
        # a bar where the line nearly stops is its own state, cut out of the
        # phrase: the band has to know to get out of the way for one bar
        # the first and last phrases are the intro and the ending: a sparse one
        # there is a quiet opening or a settling ending, not a hole in the song
        # both edges of a quiet bar are cuts: with only the bar itself, a
        # silence on the first bar of a phrase collapses into an empty section
        cuts: set[int] = set()
        if not (first or last):
            for bar in range(part.start_bar, part.end_bar):
                if bar in quiet:
                    cuts.update((bar, bar + 1))
        inner = sorted(edge for edge in cuts
                       if part.start_bar < edge < part.end_bar)
        edges = [part.start_bar, *inner, part.end_bar]
        segments = []
        last_non_break = -1
        for position in range(len(edges) - 1):
            start, end = edges[position], edges[position + 1]
            is_break = start in quiet and end == start + 1
            segments.append((start, end, is_break))
            if not is_break:
                last_non_break = position
        for position, (start, end, is_break) in enumerate(segments):
            if is_break:
                states.append(FormState(part.label, "break", start, end - start,
                                        0.3, False,
                                        "the line nearly stops here, so the band "
                                        "drops out under it"))
                continue
            seg_fill = fill and position == last_non_break and (end - start) >= 2
            why = base_why + (
                "; its last bar is the transition into the next phrase"
                if seg_fill else "")
            states.append(FormState(part.label, state, start, end - start,
                                    energy, seg_fill, why))
    return states
