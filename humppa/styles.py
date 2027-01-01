"""Playing styles: how this instrument is being played tonight.

A style is a rhythm and an articulation, not a sound. Heavy guitar is power
chords on the beat; sparse guitar is a single note and a lot of air. The writer
takes the pattern, the note length and the texture from here.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    slug: str
    name: str
    pattern: tuple[float, ...]   # beats inside the bar the part attacks on
    dur: float                   # note length in beats
    texture: str                 # block | single | arp | hold
    density: float = 1.0         # how full the loud sections get
    note: str = ""
    # What this instrument does in a loud section, when it does something else
    # there: the keys stab the off-beats under a driving band instead of holding
    # a pad through it. None means the pattern above is the whole story.
    loud_pattern: tuple[float, ...] | None = None
    loud_dur: float | None = None
    # beats this instrument sits off the grid, for pocket: the kick a hair
    # ahead, the bass a hair behind. Applied after the checks, like everything
    # else that is about playing rather than about the notes.
    microtiming: float = 0.0


STYLES = {
    "electric-guitar": [
        Style("heavy", "heavy", (0.0, 1.0, 2.0, 3.0), 0.4, "block", 1.0,
              "power chords only, on the beat"),
        Style("sparse", "sparse", (0.0, 2.5), 1.0, "single", 0.6,
              "one note at a time, lots of air"),
        Style("stabs", "stabs", (1.0, 3.0), 0.25, "block", 0.8,
              "short chords on the backbeat"),
    ],
    "acoustic-guitar": [
        Style("strummed", "strummed", (0.0, 2.0), 1.5, "block", 1.0,
              "rolled chords, two to the bar"),
        Style("picked", "picked", (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 0.4,
              "arp", 1.0, "fingerpicked, one string at a time"),
        Style("sparse", "sparse", (0.0,), 2.0, "block", 0.5,
              "one chord, held"),
    ],
    "electric-bass": [
        Style("driving", "driving", (0.0, 1.0, 2.0, 3.0, 3.5), 0.9, "single", 1.0,
              "root and fifth under the kick", microtiming=0.008),
        Style("sparse", "sparse", (0.0, 2.0), 1.8, "single", 0.6,
              "long notes, one per half bar"),
        Style("walking", "walking", (0.0, 1.0, 2.0, 3.5), 0.9, "single", 1.0,
              "walking with an approach note into every bar"),
    ],
    "drum-kit": [
        Style("rock", "rock", (0.0, 1.0, 2.0, 3.0), 0.25, "block", 1.0,
              "kick, snare, eighth hats", microtiming=-0.008),
        Style("halftime", "half-time", (0.0, 2.0), 0.25, "block", 0.7,
              "snare on three, half the motion"),
        Style("busy", "busy", (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 0.2,
              "block", 1.0, "sixteenth hats, open hat on the and of four",
              microtiming=-0.008),
    ],
    "percussion": [
        Style("shaker", "shaker", (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 0.12,
              "single", 1.0, "eighth shaker"),
        Style("tambourine", "tambourine", (1.0, 3.0), 0.12, "single", 0.8,
              "on the backbeat only"),
    ],
    "piano": [
        Style("comp", "comp", (0.0, 2.0), 1.8, "block", 1.0,
              "block chords, stabbing the off-beats when the band is loud",
              loud_pattern=(0.5, 1.5, 2.5, 3.5), loud_dur=0.3),
        Style("broken", "broken", (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 0.4,
              "arp", 1.0, "broken chords"),
        Style("sparse", "sparse", (0.0,), 3.5, "block", 0.6, "one chord a bar"),
    ],
    "electric-piano": [
        Style("comp", "comp", (0.0, 2.0), 1.5, "block", 1.0, "soft block chords"),
        Style("stab", "stab", (1.0, 3.0), 0.3, "block", 0.8, "short stabs"),
        Style("pad", "pad", (0.0,), 3.8, "hold", 0.6, "held voicing"),
    ],
    "organ": [
        Style("pad", "pad", (0.0,), 3.8, "hold", 1.0, "held chord, no dynamics"),
        Style("stab", "stab", (0.0, 2.0), 0.4, "block", 0.8, "swell on the beat"),
        # a rock organ cannot get louder, so it gets busier: the chord bites on
        # every eighth when the band is loud, and holds where it is quiet
        Style("rock", "rock", (0.0, 2.0), 1.8, "hold", 1.0,
              "held chords until the band is loud, then a chord on every eighth",
              loud_pattern=(0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5),
              loud_dur=0.22),
    ],
    "strings": [
        Style("pad", "pad", (0.0,), 3.5, "hold", 1.0, "one long bow a bar"),
        Style("swell", "swell", (0.0, 2.0), 1.6, "hold", 0.9, "two bows a bar"),
        Style("offbeat", "offbeat", (1.0, 3.0), 1.6, "hold", 0.9,
              "swells on the off-beats, out of the band's way"),
        Style("stabs", "stabs", (0.0, 1.5, 3.0), 0.5, "block", 0.8,
              "short bow strokes"),
        Style("queen", "queen", (0.0,), 3.5, "choir", 1.0,
              "up to three voices stacked under the line, the way Queen did"),
    ],
    "brass": [
        Style("stabs", "stabs", (1.0, 3.0), 0.4, "block", 1.0, "backbeat stabs"),
        Style("line", "line", (0.0, 2.0), 1.2, "single", 0.9, "a written line"),
        Style("pad", "pad", (0.0,), 3.0, "hold", 0.6, "sustained swells"),
        Style("queen", "queen", (0.0,), 3.0, "choir", 1.0,
              "up to three voices stacked under the line, the way Queen did"),
    ],
}


def styles_for(slug: str) -> list[Style]:
    return STYLES.get(slug, [])


def style_for(slug: str, wanted: str | None) -> Style:
    """The named style if this instrument has it, otherwise its first."""
    group = styles_for(slug)
    if not group:
        return Style("plain", "plain", (0.0, 2.0), 1.0, "block")
    if wanted:
        for style in group:
            if style.slug == wanted.lower():
                return style
    return group[0]


def has_style(slug: str, wanted: str | None) -> bool:
    return not wanted or any(s.slug == wanted.lower() for s in styles_for(slug))
