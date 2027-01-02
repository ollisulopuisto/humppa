"""Harmonic exploration: chord pools beyond the diatonic grid.

The arranger's default pool is the key's own diatonic chords plus the rock
borrowed chords (bVII, bVI, bIII). Exploration mode adds the rest of the
harmonic vocabulary: chromatic mediants, modal mixture, the Neapolitan,
augmented sixth chords, tritone substitutions, and secondary dominants.

Every chord here is still built from pitch classes and scored by the same
rules, so an explored arrangement is checked, played and documented exactly
like any other. Nothing here invents a note the rules cannot justify.
"""
from __future__ import annotations

from .harmony import Chord, chord_pool


# A chord's pitch classes, so exploration can ask "is this tone in the key?"
# without re-deriving intervals each time.
def _pcs(chord: Chord) -> frozenset[int]:
    return frozenset(chord.pcs)


def _add(pool: list[Chord], tonic: int, offset: int, quality: str) -> None:
    chord = Chord((tonic + offset) % 12, quality)
    if chord.name() not in {c.name() for c in pool}:
        pool.append(chord)


def borrowed_pool(tonic: int, mode: str) -> list[Chord]:
    """The diatonic pool plus modal mixture: the parallel key's chords.

    A major key borrows from its parallel minor (bVI, bIII, iv, the minor iv
    that tugs back to I), and a minor key borrows from its parallel major
    (the Picardy third, the major V that leads home). The rule set already
    knows bVII, bVI and bIII as ROCK_EXTRA; this adds the rest of the
    mixture, which is what makes a progression colour outside the key without
    leaving it.
    """
    pool = chord_pool(tonic, mode)
    if mode == "major":
        # bVI major, bIII major, iv minor, bVII dominant (already in rock)
        _add(pool, tonic, 8, "")
        _add(pool, tonic, 3, "")
        _add(pool, tonic, 5, "m")
    else:
        # Picardy third: major tonic at the end, major V, major IV
        _add(pool, tonic, 0, "")
        _add(pool, tonic, 7, "")
        _add(pool, tonic, 5, "")
    return pool


def chromatic_mediant_pool(tonic: int, mode: str) -> list[Chord]:
    """Diatonic chords plus chromatic mediants: a third away, same quality.

    C major → Ab major, E major (major mediants), F# minor, Bb minor (minor
    mediants). These chords share one tone with the tonic and slide in by a
    third, which is what makes them float rather than resolve. Radiohead's
    pool already covers some of these; this is the fuller set for a key.
    """
    pool = chord_pool(tonic, mode)
    if mode == "major":
        # major mediants: bVI, III
        _add(pool, tonic, 8, "")
        _add(pool, tonic, 4, "")
        # minor mediants: vi (already diatonic), vii° is dim, iii is diatonic
        # the colourful ones: bIII minor, #IV diminished
        _add(pool, tonic, 3, "m")
        _add(pool, tonic, 6, "dim")
    else:
        # minor key: bVI major, III major (chromatic mediants up), bII minor
        _add(pool, tonic, 8, "")
        _add(pool, tonic, 4, "")
        _add(pool, tonic, 1, "m")
    return pool


def neapolitan_pool(tonic: int, mode: str) -> list[Chord]:
    """The diatonic pool plus the Neapolitan: bII major, often in first inversion.

    In minor, the bII is the darkest borrowed chord: it sits a semitone above
    the tonic and wants to fall to it. In major it is rarer but still a colour
    chord, the "Phrygian" shade.
    """
    pool = chord_pool(tonic, mode)
    _add(pool, tonic, 1, "")      # bII major
    if mode == "minor":
        _add(pool, tonic, 1, "m7")    # bII minor 7, the softer shade
        _add(pool, tonic, 8, "m7b5")  # bVI half-dim, the other dark one
    return pool


def augmented_sixth_pool(tonic: int, mode: str) -> list[Chord]:
    """Augmented sixth chords: the pre-dominant that screams toward the dominant.

    Italian (+4 above the bass), French (+4 and +2), German (+4 and b3). Each
    is built on b6 and resolves to V: the augmented sixth (Ab-F# in C minor)
    wants to explode outward to the octave on the dominant.
    """
    pool = chord_pool(tonic, mode)
    # Italian sixth: b6 - 1 - #4 (a dominant seventh without the fifth, on b6)
    _add(pool, tonic, 8, "7")      # bII7 as the Italian sixth shape
    # French sixth: add the second degree
    _add(pool, tonic, 8, "7")      # already there; the French colour is in voicing
    # German sixth: b6 - 1 - b3 - #4, an enharmonic dominant seventh
    _add(pool, tonic, 8, "7")
    # the dominant itself gets a secondary leading tone
    _add(pool, tonic, 7, "7")
    return pool


def tritone_sub_pool(tonic: int, mode: str) -> list[Chord]:
    """Tritone substitution: V7 replaced by bII7, the chord a tritone away.

    G7 in C becomes Db7. The third and seventh of the two chords are the same
    two pitches (F and B), swapped roles, so the resolution to C is identical
    while the bass slides down by semitone instead of falling by fifth.
    """
    pool = chord_pool(tonic, mode)
    v7_root = (tonic + 7) % 12
    sub_root = (v7_root + 6) % 12      # a tritone away
    _add(pool, tonic, sub_root - tonic, "7")   # bII7 sub for V7
    # also the ii/V becomes bII/V: the sub of the whole cadence
    _add(pool, tonic, sub_root - tonic, "9")
    return pool


def secondary_dominants_pool(tonic: int, mode: str) -> list[Chord]:
    """V7 of every diatonic chord: the secondary dominant that briefly tonicises.

    In C: D7 (V of G), E7 (V of A), A7 (V of D), B7 (V of E), C7 (V of F).
    Each one points at a chord of the key and makes the arrival feel earned.
    """
    pool = chord_pool(tonic, mode)
    diatonic = ((0, ""), (2, "m"), (4, "m"), (5, ""), (7, ""), (9, "m"), (11, "dim"))
    if mode == "minor":
        diatonic = ((0, "m"), (2, "dim"), (3, ""), (5, "m"), (7, "m"), (7, ""), (8, ""), (10, ""))
    for offset, _ in diatonic:
        target = (tonic + offset) % 12
        dom = (target + 7) % 12        # the fifth above the target
        _add(pool, tonic, dom - tonic, "7")
    return pool


# The named exploration levels: each one is a superset of the one before.
LEVELS: dict[str, list[tuple[str, callable]]] = {
    "mild": [("borrowed", borrowed_pool)],
    "adventurous": [
        ("borrowed", borrowed_pool),
        ("chromatic_mediant", chromatic_mediant_pool),
        ("neapolitan", neapolitan_pool),
    ],
    "wild": [
        ("borrowed", borrowed_pool),
        ("chromatic_mediant", chromatic_mediant_pool),
        ("neapolitan", neapolitan_pool),
        ("augmented_sixth", augmented_sixth_pool),
        ("tritone_sub", tritone_sub_pool),
        ("secondary_dominants", secondary_dominants_pool),
    ],
}


def pool_for(tonic: int, mode: str, level: str = "mild") -> list[Chord]:
    """The chord pool for this key at this exploration level.

    `level` is one of "mild", "adventurous", "wild". Unknown levels fall back
    to the diatonic pool, so a mistyped level never changes the music by
    accident.
    """
    pool, _explored = _pool_for_level(tonic, mode, level)
    return pool


def _pool_for_level(tonic: int, mode: str, level: str = "mild") -> tuple[list[Chord], set[str]]:
    """The chord pool for this key at this exploration level, plus explored names.

    Returns the pool and the names of chords that are not in the base diatonic
    pool -- those are the exploration chords the scorer should favour.
    """
    base = chord_pool(tonic, mode)
    base_names = {c.name() for c in base}
    if level not in LEVELS:
        return base, set()
    pool = list(base)
    explored: set[str] = set()
    for _name, builder in LEVELS[level]:
        for chord in builder(tonic, mode):
            if chord.name() not in base_names and chord.name() not in {c.name() for c in pool}:
                pool.append(chord)
                explored.add(chord.name())
    return pool, explored
