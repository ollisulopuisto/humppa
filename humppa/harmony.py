"""Keys, chords and the harmonisation of one played line."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from .scale import KNOWN
from .smf import RawNote

NOTE_PC = {"C": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3, "E": 4, "FB": 4,
           "F": 5, "E#": 5, "F#": 6, "GB": 6, "G": 7, "G#": 8, "AB": 8, "A": 9,
           "A#": 10, "BB": 10, "B": 11, "CB": 11}

PC_NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

QUALITIES = {
    "": (0, 4, 7), "M": (0, 4, 7), "maj": (0, 4, 7), "5": (0, 7),
    "m": (0, 3, 7), "min": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11),
    "M7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "min7": (0, 3, 7, 10),
    "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10),
    "aug": (0, 4, 8), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9),
    "sus4": (0, 5, 7), "sus2": (0, 2, 7), "add9": (0, 4, 7, 14),
    "9": (0, 4, 7, 10, 14), "m9": (0, 3, 7, 10, 14),
    # Radiohead flavor: minor with a major 7th ("Pyramid Song"), a suspended
    # dominant that never resolves ("Exit Music"), a Lydian maj7#11
    # ("How to Disappear Completely"), and an added 11th for floating texture.
    "mmaj7": (0, 3, 7, 11),
    "7sus4": (0, 5, 7, 10),
    "maj7#11": (0, 4, 7, 11, 18),
    "add11": (0, 4, 7, 17),
}

MAJOR_PROFILE = (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88)
MINOR_PROFILE = (6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)


_PCS_CACHE: dict[tuple[int, str], tuple[int, ...]] = {}


@dataclass(frozen=True)
class Chord:
    root: int              # pitch class
    quality: str = ""

    @property
    def intervals(self) -> tuple[int, ...]:
        return QUALITIES.get(self.quality, QUALITIES[""])

    @property
    def pcs(self) -> tuple[int, ...]:
        # There are only so many chords in a key, and the harmony scorer asks
        # for the same ones for every bar: build each set once.
        key = (self.root, self.quality)
        hit = _PCS_CACHE.get(key)
        if hit is None:
            hit = tuple((self.root + i) % 12 for i in self.intervals)
            _PCS_CACHE[key] = hit
        return hit

    def name(self) -> str:
        return f"{PC_NAMES[self.root]}{self.quality}"

    def tone_name(self, pitch: int) -> str:
        pc = pitch % 12
        if pc not in self.pcs:
            return "outside"
        idx = self.pcs.index(pc)
        return ("root", "3rd", "5th", "7th", "9th")[idx] if idx < 5 else "tone"


def parse_chord(text: str) -> Chord | None:
    m = re.match(r"^\s*([A-Ga-g])([#b]?)([A-Za-z0-9+#°ø]*)\s*$", text.strip())
    if not m:
        return None
    letter, accidental, quality = m.groups()
    pc = NOTE_PC.get((letter.upper() + accidental).upper())
    if pc is None:
        return None
    quality = quality.replace("°", "dim").replace("ø", "m7b5")
    if quality not in QUALITIES:
        quality = ""
    return Chord(pc, quality)


def detect_key(line: list[RawNote]) -> tuple[int, str, float]:
    """Krumhansl-style pitch-class correlation. Returns (tonic pc, mode, score)."""
    hist = [0.0] * 12
    for n in line:
        hist[n.pitch % 12] += max(0.25, min(1.0, n.dur))
    if not any(hist):
        return 9, "minor", 0.0
    total = sum(hist)
    hist = [h / total for h in hist]
    best = (-9e9, 9, "minor")
    for tonic in range(12):
        for mode, profile in (("major", MAJOR_PROFILE), ("minor", MINOR_PROFILE)):
            rotated = [profile[(pc - tonic) % 12] for pc in range(12)]
            mu_p = sum(rotated) / 12
            mu_h = 1 / 12
            num = sum((h - mu_h) * (p - mu_p) for h, p in zip(hist, rotated, strict=False))
            den = (sum((h - mu_h) ** 2 for h in hist) ** 0.5) * \
                  (sum((p - mu_p) ** 2 for p in rotated) ** 0.5)
            score = num / den if den else 0.0
            if score > best[0]:
                best = (score, tonic, mode)
    return best[1], best[2], best[0]


DIATONIC_MAJOR = ((0, ""), (2, "m"), (4, "m"), (5, ""), (7, ""), (9, "m"), (11, "dim"))
ROCK_EXTRA = ((-2, ""), (-4, ""), (10, ""))     # bVII, bVI, bIII

# Radiohead flavor: chromatic mediants and non-functional chords that
# float rather than resolve. Am → F → C → G (Creep), Em → C → G → D,
# bII Neapolitan, maj7 on the bVI and bVII, suspended dominants.
RADIOHEAD_EXTRA = (
    (1, "mmaj7"),        # bII minor-major 7 (Neapolitan with tension)
    (3, "maj7"),         # bIII major 7
    (5, "maj7"),         # IV major 7 (lift)
    (8, "maj7"),         # bVI major 7 (floating)
    (10, "maj7"),        # bVII major 7 (the Beatles/Radiohead lift)
    (0, "7sus4"),        # suspended tonic
    (0, "add11"),        # added 11th texture
    (2, "mmaj7"),        # ii minor-major 7
    (5, "7sus4"),        # IV suspended dominant
    (7, "mmaj7"),        # V minor-major 7 (the "Pyramid Song" colour)
)


def merge_pools(*pools: list[Chord]) -> list[Chord]:
    """Combine chord pools, keeping the first chord of each name."""
    seen: set[str] = set()
    out: list[Chord] = []
    for pool in pools:
        for chord in pool:
            name = chord.name()
            if name not in seen:
                seen.add(name)
                out.append(chord)
    return out


def chord_pool(tonic: int, mode: str) -> list[Chord]:
    pool = [Chord((tonic + off) % 12, q) for off, q in DIATONIC_MAJOR]
    if mode == "minor":
        pool = [Chord((tonic + off) % 12, q) for off, q in
                ((0, "m"), (2, "dim"), (3, ""), (5, "m"), (7, "m"), (7, ""), (8, ""),
                 (10, ""))]
        pool.append(Chord(tonic, "m7"))
        pool.append(Chord((tonic + 10) % 12, ""))
    pool.extend(Chord((tonic + off) % 12, q) for off, q in ROCK_EXTRA)
    return merge_pools(pool)


def radiohead_pool(tonic: int, mode: str) -> list[Chord]:
    """The minor pool plus Radiohead's non-functional colour chords.

    Chromatic mediants (bIIImaj7, bVImaj7, bVIImaj7), the Neapolitan bII,
    suspended dominants, and added extensions: chords that float rather than
    resolve, which is what makes a Radiohead progression drift instead of land.
    """
    extra = [Chord((tonic + off) % 12, q) for off, q in RADIOHEAD_EXTRA]
    return merge_pools(chord_pool(tonic, mode), extra)


TRIAD_QUALITY = {(4, 7): "", (3, 7): "m", (3, 6): "dim", (4, 8): "aug"}


def _scale_triads(root: int, steps: tuple[int, ...]) -> list[Chord]:
    """Every triad the scale's own steps make, in scale order.

    Stacking every other note of a scale is what gives a mode its character: the
    second degree of the major scale is a minor triad, its seventh a diminished
    one, and a Dorian scale built the same way is the major scale from its
    second degree, chord for chord.
    """
    count = len(steps)
    out: list[Chord] = []
    for index in range(count):
        third = (steps[(index + 2) % count] - steps[index]) % 12
        fifth = (steps[(index + 4) % count] - steps[index]) % 12
        quality = TRIAD_QUALITY.get((third, fifth))
        if quality is None:
            continue
        out.append(Chord((root + steps[index]) % 12, quality))
    return out


@lru_cache(maxsize=64)
def _pool_for(root: int, steps: tuple[int, ...], name: str
              ) -> tuple[tuple[Chord, ...], str]:
    if steps == KNOWN["major"]:
        return tuple(chord_pool(root, "major")), "the set is in a major scale"
    if steps == KNOWN["minor"]:
        return tuple(chord_pool(root, "minor")), "the set is in a minor scale"
    triads = _scale_triads(root, steps)
    if len(steps) >= 5 and len(triads) >= 2:
        return (tuple(triads),
                f"the chords come from the steps of {name or 'the scale'} itself")
    # fewer notes than a triad needs: the parent scale's chords, which is what a
    # pentatonic or a blues line is played against anyway
    parent = "minor" if 3 in steps else "major"
    return (tuple(chord_pool(root, parent)),
            (f"a {len(steps)}-note scale ({name or 'it'}) makes no triads of its "
             f"own, so the chords come from the {parent} scale on the same root"))


def scale_pool(scale) -> tuple[list[Chord], str]:
    """The chords a scale's own steps make, and the reason they are these."""
    pool, why = _pool_for(scale.root, tuple(scale.steps), scale.name)
    return list(pool), why


@dataclass(frozen=True)
class ChordReason:
    """The score of one chord, kept apart so the plan can say where it came from."""

    total: float
    name: str
    root: int
    tones: int          # chord tones in the chord
    notes: int          # melody notes in the bar
    held: float         # weight of the melody the chord holds
    hits: int           # how many of them the chord holds
    outside: float      # weight of the notes it misses
    flat_nine: float    # weight of the notes a semitone over its root
    longest_in: bool    # the bar's longest note is one of its own
    motion: str         # what it does against the chord of the bar before
    motion_bonus: bool  # the root moved by a fourth or a fifth

    def describe(self, runner: ChordReason | None = None) -> str:
        """One clause a reader can check against the bar, not a verdict.

        The count of melody notes the chord holds is the first thing the rule
        looks at, so it is the first thing said. When another chord holds more
        notes and this one won anyway, the clause has to say what decided it,
        or it is not a reason at all.
        """
        bits = [f"it holds {self.hits} of the bar's {self.notes} melody notes"]
        same_root = runner is not None and runner.root == self.root
        if same_root and runner.hits == self.hits:
            # the same chord with an extension on it: the extension adds a tone
            # the bar never plays, and a chord should not claim a note nobody
            # sang
            if runner.tones > self.tones:
                extra = runner.tones - self.tones
                bits.append(f"{runner.name} says the same and adds "
                            + ("one tone" if extra == 1 else f"{extra} tones")
                            + " the bar never plays")
            elif runner.tones == self.tones:
                bits.append(f"{runner.name} scores the same, so the simpler "
                            f"name wins the tie")
        rival = (runner if runner is not None
                 and (runner.root != self.root or runner.hits != self.hits)
                 else None)
        if (rival is not None and rival.notes == self.notes
                and rival.hits != self.hits):
            bits.append(f"{rival.name} holds {rival.hits}")
        gains: list[str] = []
        if rival is not None:
            if self.longest_in and not rival.longest_in:
                gains.append(f"it keeps the bar's longest note, which "
                             f"{rival.name} drops")
            if rival.flat_nine > self.flat_nine:
                gains.append(f"{rival.name} puts a melody note a semitone over "
                             f"its root")
            if self.motion_bonus and not rival.motion_bonus:
                gains.append(self.motion)
            if not gains and rival.hits > self.hits and self.held > rival.held:
                # only when it is true: the weight the chord actually holds,
                # against the weight the rival holds
                gains.append(f"its notes carry more weight on the beats "
                             f"({self.held:.1f} against {rival.held:.1f})")
        elif self.motion_bonus:
            gains.append(self.motion)
        if gains:
            bits.append(("but " if rival is not None and rival.hits > self.hits
                         else "") + " and ".join(gains))
        return ", ".join(bits)


def explain_chord(chord: Chord, notes: list[RawNote], bar_start: float, bar_len: float,
                  previous: Chord | None, inside: list[RawNote] | None = None
                  ) -> ChordReason:
    """How well a chord carries this bar of melody, and why.

    `inside` lets a caller that already grouped the line by bar skip the filter;
    without it the bar is cut out of `notes` here, as before.
    """
    if inside is None:
        inside = [n for n in notes if bar_start - 1e-6 <= n.start < bar_start + bar_len - 1e-6]
    if not inside:
        return ChordReason(total=-1.0, name=chord.name(), root=chord.root,
                           tones=len(chord.pcs), notes=0, hits=0, held=0.0,
                           outside=0.0, flat_nine=0.0, longest_in=True,
                           motion="", motion_bonus=False)
    pcs = chord.pcs
    root = chord.root
    score = 0.0
    hits = 0
    held = 0.0
    outside = 0.0
    flat_nine = 0.0
    for n in inside:
        beat = n.start - bar_start
        weight = 1.0 if abs(beat - round(beat)) < 1e-3 else 0.6
        weight *= max(0.5, min(2.0, n.dur))
        pc = n.pitch % 12
        if pc in pcs:
            idx = pcs.index(pc)
            score += weight * (1.0 if idx == 0 else 0.85)
            hits += 1
            held += weight
        elif (pc - root) % 12 == 1:
            score -= weight * 0.7        # b9 against the root
            flat_nine += weight
        else:
            score -= weight * 0.35
            outside += weight
    # the strongest note of the bar should not be a wrong note
    longest = max(inside, key=lambda n: n.dur)
    longest_in = longest.pitch % 12 in pcs
    if not longest_in:
        score -= 0.8
    motion = ""
    motion_bonus = False
    if previous is not None:
        interval = (chord.root - previous.root) % 12
        if interval in (5, 7):
            score += 0.5                 # root motion by fourth or fifth
            motion = ("a fourth up from the bar before" if interval == 5
                      else "a fifth up from the bar before")
            motion_bonus = True
        elif chord.root == previous.root:
            score -= 0.4                 # sitting on one chord
            motion = "the same root as the bar before"
    return ChordReason(total=score, name=chord.name(), root=root,
                       tones=len(pcs), notes=len(inside), hits=hits, held=held,
                       outside=outside, flat_nine=flat_nine,
                       longest_in=longest_in, motion=motion,
                       motion_bonus=motion_bonus)


def score_chord(chord: Chord, notes: list[RawNote], bar_start: float, bar_len: float,
                previous: Chord | None, inside: list[RawNote] | None = None) -> float:
    """How well a chord carries this bar of melody. The number `explain_chord` builds."""
    return explain_chord(chord, notes, bar_start, bar_len, previous, inside).total


def rubs(chord: Chord, pitch: int) -> bool:
    """Is this note outside the chord and a semitone from one of its tones?

    A sung G natural over the G sharp of an E7 is the plainest case: both notes
    claim the same place in the scale, so one of them sounds like a mistake.
    """
    pc = pitch % 12
    return pc not in chord.pcs and any((tone - pc) % 12 in (1, 11) for tone in chord.pcs)


def suspended(chord: Chord, scale=None) -> Chord | None:
    """The same preparation with its third held up to the fourth.

    It still pulls to the next bar, and it leaves the third to whoever is
    singing one of their own.
    """
    fourth = (chord.root + 5) % 12
    if scale is not None and fourth not in scale.pcs:
        return None
    return Chord(chord.root, "sus4")


def second_chord(current: Chord, nxt: Chord, scale=None) -> tuple[Chord, str] | None:
    """The chord for the second half of a bar whose next bar lands somewhere new.

    The dominant of the chord the next bar lands on: the fifth above its root, as
    a seventh. It is the oldest preparation there is, and it is what makes an
    arrival sound earned instead of stepped to. None when the bar is not going
    anywhere, or when the chord that would prepare it is the one already playing.

    When the set is in a scale, the preparation is built from that scale's notes:
    a dominant seventh's flat seventh is a borrowing, and a set that says Dorian
    should not be handed a Bb to prepare a chord that has none.
    """
    if nxt.name() == current.name():
        return None
    root = (nxt.root + 7) % 12
    if scale is None:
        dominant = Chord(root, "7")
    else:
        pcs = set(scale.pcs)
        third = 4 if (root + 4) % 12 in pcs else (3 if (root + 3) % 12 in pcs else None)
        if third is None:
            return None
        seventh = 10 if (root + 10) % 12 in pcs else None
        dominant = Chord(root, {(4, 10): "7", (4, None): "",
                                (3, 10): "m7", (3, None): "m"}[(third, seventh)])
    if dominant.name() == current.name():
        return None
    return dominant, (f"the fifth of {PC_NAMES[nxt.root]} in the second half, so "
                      f"the {nxt.name()} of the next bar lands instead of arriving")


def harmonise(line: list[RawNote], tonic: int, mode: str, bars: int,
              bar_len: float, seed_hint: list[Chord] | None = None, scale=None,
              pool: list[Chord] | None = None,
              explored: set[str] | None = None,
              explore_level: str | None = None
              ) -> list[list[tuple[Chord, float]]]:
    """Top three chords per bar, best first.

    Chords from the explored pool get a scoring bonus so they can actually win:
    the higher the level, the bigger the bonus. Otherwise diatonic chords always
    carry the bar and mild/adventurous/wild sound identical.
    """
    if pool is not None:
        chords = pool
    elif scale is not None:
        chords = scale_pool(scale)[0]
    else:
        chords = chord_pool(tonic, mode)
    # Exploration bonus: the higher the level, the more a chord outside the base
    # pool is encouraged to win. The bonus lifts its score so a good explored
    # chord can beat a mediocre diatonic one.
    bonus = {"mild": 0.4, "adventurous": 0.8, "wild": 1.2}.get(explore_level, 0.0)
    # Group the line by bar once: every candidate chord for a bar was re-cutting
    # the same notes out of the whole line, once per candidate.
    by_bar: list[list[RawNote]] = [[] for _ in range(bars)]
    for n in line:
        index = int((n.start + 1e-6) // bar_len)
        if 0 <= index < bars:
            by_bar[index].append(n)
    out: list[list[tuple[Chord, float]]] = []
    previous: Chord | None = None
    for bar in range(bars):
        start = bar * bar_len
        inside = by_bar[bar]
        if not inside:
            fallback = previous if previous is not None else (
                chords[0] if scale is not None else Chord(tonic, "m" if mode == "minor" else ""))
            scored = [(fallback, 0.0)] + [
                (c, -1.0) for c in chords if c.name() != fallback.name()]
        else:
            scored = [(c, score_chord(c, line, start, bar_len, previous, inside)
                       + (bonus if explored and c.name() in explored else 0.0))
                      for c in chords]
            # a tie goes to the chord with fewer tones, so a bar that does not use
            # the seventh is not handed a seventh chord; the name is only there to
            # make the order total
            scored.sort(key=lambda item: (-item[1], len(item[0].pcs), item[0].name()))
        if seed_hint and bar < len(seed_hint) and seed_hint[bar] is not None:
            hinted = seed_hint[bar]
            scored = [(hinted, 99.0)] + [(c, s) for c, s in scored if c.name() != hinted.name()]
        out.append(scored[:3])
        previous = scored[0][0]
    return out
