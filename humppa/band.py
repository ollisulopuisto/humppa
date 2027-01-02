"""The whole band from one line: every part written against the ones before it.

Two ways in use this: the file command, which arranges a band around a MIDI line
and writes the tracks out, and the device, where one press arranges the same
band into the open Live set. It is the same code either way, so a band written
from a file and a band written into Live are the same notes.

The order is the point. The bass takes the bottom first, the guitar takes the
middle, the keys are pushed above the sung line so they cannot sit on it, and
the drums are written last because they only need the pulse. Each part is
checked against everything already written before the next one starts.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from . import arrange, collisions, division, drummap, feel, slides
from . import counter as countermod
from . import fretboard as fb
from . import parts as partsmod
from .arrange import make_plan
from .instruments import INSTRUMENTS, Instrument
from .plan import Plan
from .space import Space
from .styles import style_for

# The band the arranger writes. The sung line is the melody, so there is no lead
# part here: four parts around the line, five tracks in all. A take may ask for
# more — strings, brass, percussion — and they are written on top, in order.
BAND = ("bass", "rhythm", "harmony", "drums")
DEFAULT_INSTRUMENT = {"bass": "electric-bass", "rhythm": "electric-guitar",
                      "harmony": "piano", "drums": "drum-kit",
                      "strings": "strings", "brass": "brass",
                      "percussion": "percussion"}


@dataclass(frozen=True)
class Take:
    """One way for the whole band to play the line: a style for each part."""

    name: str
    styles: dict[str, str]
    note: str
    radiohead: bool = False


# The styles are cast together because they collide together. Every combination
# was run over the demo and a dozen random tunes: broken piano chords land on
# the guitar's short notes in nearly every bar, so no take has them, and these
# four leave about as few clashes as the first one always has, or fewer.
TAKES = (
    Take("straight", {"bass": "driving", "rhythm": "heavy", "harmony": "comp",
                      "drums": "rock"}, "the band as it plays by default"),
    Take("strut", {"bass": "walking", "rhythm": "stabs", "harmony": "comp",
                   "drums": "rock"}, "a walking bass and a guitar on the backbeat"),
    Take("laid back", {"bass": "sparse", "rhythm": "sparse", "harmony": "sparse",
                       "drums": "halftime"}, "long notes, half the motion, room for the line"),
    Take("full tilt", {"bass": "walking", "rhythm": "heavy", "harmony": "comp",
                       "drums": "busy"}, "everybody in, the busy kit from the first bar"),
    Take("with strings", {"bass": "sparse", "rhythm": "heavy", "harmony": "comp",
                          "drums": "halftime", "strings": "offbeat"},
          "long bass, heavy guitar, drums pulled back, strings swelling on the off-beats"),
    Take("full band", {"bass": "driving", "rhythm": "stabs", "harmony": "comp",
                       "drums": "busy", "strings": "swell", "percussion": "shaker"},
          "driving bass, stabs, busy kit, strings and shaker on top"),
    Take("ballad", {"bass": "sparse", "rhythm": "sparse", "harmony": "sparse",
                    "drums": "halftime", "strings": "offbeat"},
          "space: held chords, slow bass, strings on the off-beats, drums that barely move"),
    Take("radiohead", {"bass": "sparse", "rhythm": "heavy", "harmony": "sparse",
                       "strings": "offbeat", "drums": "halftime"},
          "textural: sparse bass, heavy guitar, held chord, strings off-beats, halftime kit",
          radiohead=True),
)


@dataclass
class BandPart:
    role: str
    instrument: Instrument | None
    part: partsmod.Part
    style: object | None = None


@dataclass
class Band:
    plan: Plan
    line: list[fb.Note]
    parts: dict[str, BandPart] = field(default_factory=dict)
    findings: list = field(default_factory=list)
    take: Take = TAKES[0]

    def notes(self, role: str) -> list[fb.Note]:
        item = self.parts.get(role)
        return item.part.notes if item else []

    def summary(self) -> list[dict]:
        return [{"role": role, "instrument": self.parts[role].instrument.name,
                 "style": getattr(self.parts[role].style, "slug", ""),
                 "notes": len(self.parts[role].part.notes)}
                for role in BAND if role in self.parts]


def arrange_band(line: list[fb.Note], bpm: float, bar_len: float, bars: int,
                 tonic: int | None = None, mode: str | None = None,
                 seed: int = 7, swing: float = 0.0, humanise: float = 0.12,
                 drum_map=None, metre: tuple[int, int] | None = None,
                 scale=None, feel_sections: bool = False,
                 take: int = 0, loops: bool = False,
                 plan: Plan | None = None,
                 instrument_overrides: dict[str, str] | None = None,
                 explore: str | None = None,
                 bass_slides: bool = False) -> Band:
    """Write the whole band around `line`. Rules only, no model, no network.

    `take` counts from zero and goes round: each one casts the band in other styles.
    A band that `loops` plays its last bar into its first.

    `plan`, when given, is used instead of building one from the line: song mode
    builds one plan from many sections, and every part is written against it.

    `bass_slides` joins some of the bass's neighbouring notes after everything else.
    """
    cast = TAKES[take % len(TAKES)]
    # a line, whatever the caller handed over: a clip's raw notes overlap, and a
    # pass that asks how long a note lasts would hear a different line from the
    # one the file command reads
    line = arrange.melody_of(line)
    if plan is None:
        plan = make_plan(line, bpm, bar_len, bars, tonic, mode, metre, scale,
                         explore=explore, radiohead=cast.radiohead)
    plan.loops = loops
    rng = random.Random(seed)
    space = Space()
    space.add("line", line)
    band = Band(plan=plan, line=line, take=cast)

    def finish(role: str, instrument: Instrument, notes: list[fb.Note]) -> list[fb.Note]:
        return arrange.finish_part(notes, instrument, space, plan, role, bpm)

    overrides = instrument_overrides or {}

    def inst_for(role: str, default: str) -> Instrument:
        slug = overrides.get(role, default)
        return INSTRUMENTS[slug]

    bass_inst = inst_for("bass", DEFAULT_INSTRUMENT["bass"])
    bass_style = style_for(bass_inst.slug, cast.styles["bass"])
    plan.decide("style", "the bass", bass_style.name, bass_style.note)
    bass, bass_log = partsmod.bass_part(plan, None, rng, space, bass_style)
    bass.notes = finish("bass", bass_inst, bass.notes)
    space.add("bass", bass.notes)
    band.parts["bass"] = BandPart("bass", bass_inst, bass, bass_style)
    plan.add_notes(bass_log)

    guitar_inst = inst_for("rhythm", DEFAULT_INSTRUMENT["rhythm"])
    guitar_style = style_for(guitar_inst.slug, cast.styles["rhythm"])
    plan.decide("style", "the guitar", guitar_style.name, guitar_style.note)
    guitar = partsmod.guitar_part(plan, space, guitar_inst, guitar_style, rng)
    guitar.notes = finish("rhythm", guitar_inst, guitar.notes)
    space.add("guitar", guitar.notes)
    band.parts["rhythm"] = BandPart("rhythm", guitar_inst, guitar, guitar_style)

    keys_inst = inst_for("harmony", DEFAULT_INSTRUMENT["harmony"])
    keys_style = style_for(keys_inst.slug, cast.styles["harmony"])
    plan.decide("style", "the keys", keys_style.name, keys_style.note)
    plan.bands["keys"] = (64, 88)      # the piano sits above the sung line here
    keys = partsmod.keys_part(plan, space, keys_inst, keys_style, rng)
    keys.notes = finish("harmony", keys_inst, keys.notes)
    space.add("keys", keys.notes)
    band.parts["harmony"] = BandPart("harmony", keys_inst, keys, keys_style)

    # one chord, divided: the part that yields moves off the tones the others
    # are already sounding, so the band plays the chord instead of tripling it
    divided = division.reconcile(
        {"bass": bass.notes, "guitar": guitar.notes, "keys": keys.notes,
         "line": line}, plan,
        {"bass": bass_inst, "guitar": guitar_inst, "keys": keys_inst})
    bass.notes, guitar.notes, keys.notes = (divided["bass"], divided["guitar"],
                                            divided["keys"])
    for name, notes in (("bass", bass.notes), ("guitar", guitar.notes),
                        ("keys", keys.notes)):
        space.replace(name, notes)

    # a bassline leaves the top of the arrangement empty, so the counter
    # answers it there; a sung line is already the tune and gets nothing
    lead = countermod.write(plan, space, line)
    if lead.notes:
        space.add("counter", lead.notes)
        band.parts["lead"] = BandPart("lead", None, lead)

    drums_inst = inst_for("drums", DEFAULT_INSTRUMENT["drums"])
    drums_style = style_for(drums_inst.slug, cast.styles["drums"])
    plan.decide("style", "the drums", drums_style.name, drums_style.note)
    drums = partsmod.drums_part(plan, drums_style, drum_map or drummap.GM,
                                bass=bass.notes, line=line)
    # pocket: the offset is a style parameter, applied after the checks
    bass.notes = feel.offset(bass.notes, bass_style.microtiming)
    guitar.notes = feel.offset(guitar.notes, guitar_style.microtiming)
    keys.notes = feel.offset(keys.notes, keys_style.microtiming)
    drums.notes = feel.offset(drums.notes, drums_style.microtiming)
    band.parts["drums"] = BandPart("drums", drums_inst, drums, drums_style)

    # extra voices the take asked for: strings, brass, percussion, written on
    # top of the band so they play against what is already there
    for role in ("strings", "brass", "percussion"):
        if role not in cast.styles:
            continue
        inst = inst_for(role, DEFAULT_INSTRUMENT[role])
        style = style_for(inst.slug, cast.styles[role])
        plan.decide("style", f"the {role}", style.name, style.note)
        if role == "strings" and inst.slug == "strings" and style.texture != "choir":
            part, _problems = arrange._string_section(
                plan, space, style, bpm, band_key="strings")
            band.parts[role] = BandPart(role, inst, part, style)
            continue
        if role == "percussion":
            part = partsmod.perc_part(plan, space, style, rng)
        else:
            part = partsmod.sustain_part(plan, space, inst, role, style, rng)
        part.notes = finish(role, inst, part.notes)
        space.add(role, part.notes)
        band.parts[role] = BandPart(role, inst, part, style)

    # the piece ends at the last bar line, whatever the metre is: the patterns
    # are written in four-four, and a three-beat bar has no beat 3.5. A note
    # ringing over the line is a last chord; one starting after it is not in
    # the piece at all.
    limit = plan.bars * plan.bar_len
    for item in band.parts.values():
        item.part.notes = [note for note in item.part.notes if note.start < limit - 1e-3]

    checked = {"line": line, "bass": bass.notes, "guitar": guitar.notes,
               "keys": keys.notes, "drums": drums.notes}
    for role in ("strings", "brass", "percussion"):
        if role in band.parts:
            checked[role] = band.parts[role].part.notes
    if "lead" in band.parts:
        checked["lead"] = band.parts["lead"].part.notes
    band.findings = collisions.check(plan, checked)

    # feel last, after the checks, like every other path: the checks above
    # describe the grid, this is how the part is played
    if humanise or swing:
        for role in ("bass", "rhythm", "harmony"):
            item = band.parts[role]
            if feel_sections:
                item.part.notes = feel.by_section(item.part.notes, plan,
                                                  amount=humanise, swing=swing,
                                                  seed=seed)
            else:
                item.part.notes = feel.humanise(item.part.notes, amount=humanise,
                                                swing=swing, seed=seed,
                                                bar_len=plan.bar_len)
    if bass_slides and bass_inst.board is not None:
        # an overlap on purpose, so after every pass that would trim it
        bass.notes = slides.add(bass.notes, bass_inst.board, bpm)
    return band
