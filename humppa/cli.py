"""Command line: one played line in, a band arrangement out."""
from __future__ import annotations

import argparse
import math
import random

from . import (
    collisions,
    controls,
    division,
    drummap,
    feel,
    harmony,
    physics,
    pocket,
    render,
    slides,
    smf,
    techniques,
)
from . import counter as countermod
from . import decisions as decisionsmod
from . import explore as exploremod
from . import fretboard as fb
from . import parts as partsmod
from .arrange import _avoid, add_second_chords
from .harmony import PC_NAMES, Chord, merge_pools, radiohead_pool
from .instruments import INSTRUMENTS
from .llm import Model
from .plan import Plan, build_sections
from .space import Space
from .styles import style_for

NOTE_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_pitch(name: str) -> int:
    letter = name[0].upper()
    rest = name[1:]
    accidental = 0
    if rest[:1] in ("#", "b"):
        accidental = 1 if rest[0] == "#" else -1
        rest = rest[1:]
    octave = int(rest)
    return 12 * (octave + 1) + NOTE_OFFSETS[letter] + accidental


def demo_line() -> smf.MidiFile:
    """A sung line in A minor, sixteen bars, so the tool runs with no input."""
    phrase = [
        ("A4", 0, 1), ("C5", 1, 0.5), ("B4", 1.5, 0.5), ("A4", 2, 1), ("E4", 3, 1),
        ("F4", 4, 1), ("A4", 5, 1), ("C5", 6, 2),
        ("D5", 8, 1), ("C5", 9, 1), ("A4", 10, 0.5), ("G4", 10.5, 0.5), ("A4", 11, 1),
        ("E4", 12, 4),
        ("A4", 16, 1), ("C5", 17, 1), ("E5", 18, 2), ("D5", 20, 1), ("C5", 21, 1),
        ("B4", 22, 2),
        ("A4", 24, 2), ("G4", 26, 1), ("F4", 27, 1),
        ("E4", 28, 2), ("G4", 30, 1), ("B4", 31, 1),
        ("A4", 32, 4),
    ]
    track = smf.Track(name="Line", channel=3)
    for name, start, dur in phrase:
        track.notes.append(smf.RawNote(midi_pitch(name), start, dur, 96, 3))
    onsets = {start for _name, start, _dur in phrase}
    for name, start, dur in phrase:
        # the repeat is the same pitches a phrase later, and the copy of the
        # first note would sit on the beat the phrase itself ends on: one line,
        # one note there
        if start >= 32 or start + 32 in onsets:
            continue
        track.notes.append(smf.RawNote(midi_pitch(name), start + 32, dur, 92, 3))
    track.notes.sort(key=lambda n: n.start)
    return smf.MidiFile(ppq=480, tempo=96.0, tracks=[track])


class Chooser:
    """Wraps the model: counts calls, stops asking once the budget is spent."""

    def __init__(self, model: Model | None, max_calls: int):
        self.model = model
        self.max_calls = max_calls
        self.used = 0

    def pick(self, kind: str, context: dict, options: list[str]):
        if not self.model or not self.model.available or self.used >= self.max_calls:
            return None
        # the budget is spent by asking, not by being answered: a model that
        # times out every time would otherwise be asked for ever
        self.used += 1
        return self.model.pick(kind, context, options)


def arrange(midi: smf.MidiFile, args) -> tuple[Plan, dict, dict, list]:
    line = smf.melody_line(midi)
    if not line:
        raise SystemExit("the input has no notes")
    bpm = float(args.tempo or midi.tempo or 120.0)
    # a bar is as wide as the file says it is, in quarter-note beats: 3/4 and
    # 6/8 are both three, 7/8 is three and a half. A file with no signature
    # event arrives as 4/4, which is what this used to assume for everything.
    numerator, denominator = midi.signature
    bar_len = numerator * 4.0 / denominator
    length = max(n.start + n.dur for n in line)
    bars = max(1, math.ceil(length / bar_len - 1e-6))

    tonic, mode, confidence = harmony.detect_key(line)
    if args.key:
        chord = harmony.parse_chord(args.key)
        if chord:
            tonic = chord.root
            mode = "minor" if chord.quality.startswith("m") else "major"

    sections = build_sections(bars, line, bar_len)
    plan = Plan(bpm=bpm, bar_len=bar_len, bars=bars, tonic=tonic, mode=mode,
                sections=sections, signature=midi.signature,
                chords=[Chord(tonic, "m" if mode == "minor" else "")] * bars)
    if args.key and harmony.parse_chord(args.key):
        plan.decide("key", "the arrangement", f"{PC_NAMES[tonic]} {mode}",
                    "it was asked for on the command line, not detected")
    else:
        plan.decide("key", "the arrangement", f"{PC_NAMES[tonic]} {mode}",
                    f"the line's notes weigh toward it (confidence {confidence:.2f})")
    plan.log(f"read {len(line)} notes, {bars} bars at {bpm:g} bpm")
    for section in sections:
        plan.decide("section", decisionsmod.section_label(section),
                    f"{section.state}, {section.bars} bars at energy "
                    f"{section.energy:.2f}"
                    + (", fill on its last bar" if section.fill else ""),
                    section.why)

    chooser = Chooser(None if args.llm == "off" else Model(
        endpoint=args.endpoint, model=args.model, temperature=args.temperature,
        timeout=args.timeout), args.max_calls)

    for section in sections:
        range_text = f"{section.start_bar + 1}-{section.end_bar}"
        answer = chooser.pick("driver", {
            "section": section.name, "bars": range_text,
            "energy": f"{section.energy:.2f}", "line_range": "A3 to E5",
        }, ["1", "2"])
        if answer and answer[0] == "2":
            section.driver = "keys"
            section.driver_why = (f"the arranger model chose it "
                                  f"({answer[1] or 'no reason given'})")
            plan.decide("driver", decisionsmod.section_label(section),
                        "the keys drive, the guitar holds texture",
                        section.driver_why, source="model")
        else:
            section.driver = "guitar"
            section.driver_why = ("the guitar owns the mid register and the line "
                                  "sits above it, so the keys hold texture")
            plan.decide("driver", decisionsmod.section_label(section),
                        "the guitar drives, the keys hold texture",
                        section.driver_why)

    pool = None
    explored = None
    explore_level = None
    if getattr(args, "explore", None):
        pool, explored = exploremod._pool_for_level(tonic, mode, args.explore)
        explore_level = args.explore
    if getattr(args, "radiohead", False):
        pool = merge_pools(pool or [], radiohead_pool(tonic, mode))
    candidates = harmony.harmonise(line, tonic, mode, bars, bar_len, pool=pool,
                                   explored=explored, explore_level=explore_level)
    rng = random.Random(args.seed)
    for bar in range(bars):
        options = candidates[bar]
        top, second = options[0], options[1] if len(options) > 1 else options[0]
        chosen = top[0]
        source = "rules"
        why = ""
        if second[0].name() != top[0].name() and abs(top[1] - second[1]) < 0.35:
            inside = [n for n in line
                      if bar * bar_len - 1e-6 <= n.start < (bar + 1) * bar_len - 1e-6]
            melody = ", ".join(f"{fb.pitch_name(n.pitch)} ({n.dur:g})" for n in inside[:6])
            previous = plan.chords[bar - 1].name() if bar else "none"
            answer = chooser.pick("chord", {
                "key": f"{PC_NAMES[tonic]} {mode}", "section": plan.section_of(bar).name,
                "bar": bar + 1, "melody": melody or "empty",
                "previous": previous,
                "options": [c.name() for c, _ in options],
            }, ["1", "2", "3"])
            if answer and answer[0] in ("1", "2", "3"):
                index = int(answer[0]) - 1
                if index < len(options):
                    chosen = options[index][0]
                    source = "model"
                    why = (f"the arranger model chose it over {top[0].name()} "
                           f"({answer[1] or 'no reason given'})")
        previous = plan.chords[bar - 1] if bar else None
        bar_start = bar * bar_len
        inside = [n for n in line
                  if bar_start - 1e-6 <= n.start < bar_start + bar_len - 1e-6]
        if not why:
            runner = options[1][0] if len(options) > 1 else None
            mine = harmony.explain_chord(chosen, line, bar_start, bar_len,
                                         previous, inside)
            theirs = (harmony.explain_chord(runner, line, bar_start, bar_len,
                                            previous, inside) if runner else None)
            why = mine.describe(theirs)
        plan.chords[bar] = chosen
        plan.decide("chord", f"bar {bar + 1}", chosen.name(), why, source=source)

    add_second_chords(plan, line)

    line_notes = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
                  for n in line]
    space = Space()
    space.add("line", line_notes)

    bass_inst = INSTRUMENTS["electric-bass"]
    bass_style = style_for("electric-bass", None)
    plan.decide("style", "the bass", bass_style.name, bass_style.note)
    bass, bass_log = partsmod.bass_part(plan, chooser, rng, space, bass_style)
    bass.notes = physics.apply(bass.notes, bass_inst, plan.bpm)
    space.add("bass", bass.notes)

    guitar_inst = INSTRUMENTS["electric-guitar"]
    guitar_style = style_for("electric-guitar", None)
    plan.decide("style", "the guitar", guitar_style.name, guitar_style.note)
    guitar = partsmod.guitar_part(plan, space, guitar_inst, guitar_style, rng)
    guitar.notes = physics.apply(guitar.notes, guitar_inst, plan.bpm)
    guitar.notes = _avoid(guitar.notes, space, guitar_inst, allow_move=False,
                          band=plan.bands["guitar"], plan=plan, part="guitar")
    space.add("guitar", guitar.notes)

    keys_inst = INSTRUMENTS["piano"]
    plan.bands["keys"] = (64, 88)      # the piano sits above the sung line here
    keys_style = style_for("piano", None)
    plan.decide("style", "the keys", keys_style.name, keys_style.note)
    keys = partsmod.keys_part(plan, space, keys_inst, keys_style, rng)
    keys.notes = physics.apply(keys.notes, keys_inst, plan.bpm)
    keys.notes = _avoid(keys.notes, space, keys_inst, band=plan.bands["keys"],
                        plan=plan, part="keys")
    keys.notes = physics.apply(keys.notes, keys_inst, plan.bpm)
    keys.notes = _avoid(keys.notes, space, keys_inst, allow_move=False,
                        band=plan.bands["keys"], plan=plan, part="keys")
    space.add("keys", keys.notes)

    # one chord, divided: the part that yields moves off the tones the others
    # are already sounding
    divided = division.reconcile(
        {"bass": bass.notes, "guitar": guitar.notes, "keys": keys.notes,
         "line": line_notes}, plan,
        {"bass": bass_inst, "guitar": guitar_inst, "keys": keys_inst})
    bass.notes, guitar.notes, keys.notes = (divided["bass"], divided["guitar"],
                                            divided["keys"])
    for name, notes in (("bass", bass.notes), ("guitar", guitar.notes),
                        ("keys", keys.notes)):
        space.replace(name, notes)

    # a bassline leaves the top empty: the counter answers it in the gaps
    lead = countermod.write(plan, space, line_notes)
    if lead.notes:
        space.add("counter", lead.notes)

    drums_style = style_for("drum-kit", None)
    plan.decide("style", "the drums", drums_style.name, drums_style.note)
    drum_map = getattr(args, "drum_map", None) or drummap.GM
    plan.decide("drum map", "the drums", drum_map.name,
                drum_map.note or "the shipped map")
    drums = partsmod.drums_part(plan, drums_style, drum_map, bass=bass.notes,
                               line=line_notes)
    kick_pitch = drum_map.note_for("kick")
    pocket_score = pocket.score([n.start for n in drums.notes if n.pitch == kick_pitch],
                                [n.start for n in bass.notes])
    plan.decide("pocket", "the drums and the bass", f"{pocket_score:.2f}",
                pocket.words(pocket_score))
    plan.add_notes(bass_log)

    if chooser.model is not None:
        if chooser.model.calls:
            plan.log(f"arranger model answered {chooser.model.calls} question(s)")
        if chooser.model.failures:
            plan.log("model problems: " + "; ".join(chooser.model.failures[:3]))
        if not chooser.model.available:
            plan.log("model unreachable, everything decided by the rules")

    # pocket: each instrument sits a hair off the grid, after its checks, so a
    # part is verified where the grid says it is and then played where the
    # player would have put it
    bass.notes = feel.offset(bass.notes, bass_style.microtiming)
    guitar.notes = feel.offset(guitar.notes, guitar_style.microtiming)
    keys.notes = feel.offset(keys.notes, keys_style.microtiming)
    drums.notes = feel.offset(drums.notes, drums_style.microtiming)

    # the piece ends at the last bar line of the metre the file stated: the
    # patterns are written in four-four, and a three-beat bar has no beat 3.5.
    # A note that rings over the line is a last chord; a note that starts after
    # it is in a bar the piece does not have.
    limit = plan.bars * plan.bar_len
    for written in (bass, guitar, keys, drums):
        written.notes = [n for n in written.notes if n.start < limit - 1e-3]

    bundle = {"line": line_notes, "bass": bass.notes, "guitar": guitar.notes,
              "keys": keys.notes, "drums": drums.notes}
    parts_out = {"bass": bass, "guitar": guitar, "keys": keys, "drums": drums,
                 "line": line_notes}
    if lead.notes:
        bundle["lead"] = lead.notes
        parts_out["lead"] = lead
    return plan, bundle, parts_out, line


def to_track(part, name: str, profile=None, bpm: float = 120.0) -> smf.Track:
    track = smf.Track(name=name, channel=part.channel, program=part.program,
                      drum=part.drum)
    for n in part.notes:
        track.notes.append(smf.RawNote(n.pitch, n.start, n.dur, n.velocity,
                                      9 if part.drum else part.channel))
    if profile is not None:
        channel = 9 if part.drum else part.channel
        for control in profile.messages(techniques.annotate(part.notes, bpm), channel):
            track.controls.append((control.beat, control.payload))
    return track


MIN_TEMPO = 20.0
MAX_TEMPO = 400.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="humppa",
        description="Play one line; get a rock band arranged around it.")
    parser.add_argument("--in", dest="input", help="MIDI file with the line you played")
    parser.add_argument("--demo", action="store_true", help="use the built-in A minor line")
    parser.add_argument("--out", default="band.mid", help="where to write the arrangement")
    parser.add_argument("--plan-md", default=None, help="write the plan sheet here")
    parser.add_argument("--slides", action="store_true",
                        help="let the bass slide into some of its notes; the two notes "
                             "overlap, for a synth that plays legato or a control "
                             "profile such as modo-bass-2")
    parser.add_argument("--controls", default="none",
                        help="which control profile the bass goes through: a "
                             "shipped name, or a path to a profile of your own")
    parser.add_argument("--drum-map", default="gm",
                        help="which drum map to write the drums through: a "
                             "shipped name, or a path to a map of your own")
    parser.add_argument("--png", default=None, help="write a piano roll here")
    parser.add_argument("--tab", default=None, help="write a bass tab here")
    parser.add_argument("--print-tab", action="store_true", help="print the bass tab")
    parser.add_argument("--tempo", type=float, default=None)
    parser.add_argument("--key", default=None, help="force a key, e.g. Am")
    parser.add_argument("--explore", choices=["mild", "adventurous", "wild"],
                        default=None, help="harmonic exploration level: mild "
                        "adds modal mixture, adventurous adds chromatic "
                        "mediants and the Neapolitan, wild adds augmented "
                        "sixths, tritone substitutions and secondary dominants")
    parser.add_argument("--radiohead", action="store_true", default=False,
                        help="harmonise with Radiohead's non-functional colour "
                        "chords: chromatic mediants, suspended dominants, "
                        "added extensions — chords that float rather than land")
    # off by default: probing for a local model made the documented demo
    # command write "model unreachable" into the plan sheet on a machine that
    # never asked for a model, so the shipped plan could not be reproduced
    parser.add_argument("--llm", choices=["auto", "off", "on"], default="off")
    parser.add_argument("--endpoint", default="http://127.0.0.1:5801")
    parser.add_argument("--model", default=None)
    parser.add_argument("--temperature", type=float, default=0.4)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--max-calls", type=int, default=12)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)

    if not args.input and not args.demo:
        parser.error("give --in line.mid or --demo")

    # A number the arranger cannot use has to be refused here, in words: it
    # used to reach the writer and come back as a traceback from inside it.
    if args.tempo is not None and (not math.isfinite(args.tempo)
                                   or not MIN_TEMPO <= args.tempo <= MAX_TEMPO):
        print(f"cannot use that tempo: {args.tempo:g} bpm, and this arranger "
              f"works between {MIN_TEMPO:g} and {MAX_TEMPO:g}")
        return 1
    if args.key is not None and harmony.parse_chord(args.key) is None:
        print(f"cannot read the key {args.key!r}: try something like Am, F or "
              f"C#m")
        return 1

    try:
        args.drum_map = drummap.load(args.drum_map)
    except (OSError, ValueError) as exc:
        print(f"cannot use that drum map: {exc}")
        return 1
    try:
        controls_profile = controls.load(args.controls)
    except (OSError, ValueError) as exc:
        print(f"cannot use that control profile: {exc}")
        return 1

    if args.demo:
        midi = demo_line()
    else:
        try:
            midi = smf.read(args.input)
        except OSError as exc:
            print(f"cannot read {args.input}: {exc}")
            return 1
        except ValueError as exc:
            print(f"cannot read {args.input}: {exc}")
            return 1
    plan, bundle, part_objects, line = arrange(midi, args)

    bass_problems = (fb.validate(fb.BASS, part_objects["bass"].notes, plan.bpm) +
                     physics.check(part_objects["bass"].notes,
                                   INSTRUMENTS["electric-bass"], plan.bpm))
    guitar_problems = (fb.validate(fb.GUITAR, part_objects["guitar"].notes, plan.bpm) +
                       physics.check(part_objects["guitar"].notes,
                                     INSTRUMENTS["electric-guitar"], plan.bpm))
    keys_problems = physics.check(part_objects["keys"].notes, INSTRUMENTS["piano"], plan.bpm)
    findings = collisions.check(plan, bundle)
    if args.slides:
        # an overlap on purpose, so after the checks that refuse one
        part_objects["bass"].notes = slides.add(part_objects["bass"].notes, fb.BASS,
                                                plan.bpm)
        bundle["bass"] = part_objects["bass"].notes

    # the arrangement is in the metre it was written in, and so is the file
    out = smf.MidiFile(ppq=midi.ppq, tempo=plan.bpm, signature=midi.signature)
    out.tracks.append(smf.Track(name="Line", channel=3,
                                notes=[smf.RawNote(n.pitch, n.start, n.dur,
                                                   n.velocity, 3) for n in line]))
    out.tracks.append(to_track(part_objects["bass"], "Bass", controls_profile,
                               plan.bpm))
    out.tracks.append(to_track(part_objects["guitar"], "Guitar"))
    out.tracks.append(to_track(part_objects["keys"], "Keys"))
    if "lead" in part_objects:
        out.tracks.append(to_track(part_objects["lead"], "Counter"))
    out.tracks.append(to_track(part_objects["drums"], "Drums"))
    for bar in range(plan.bars):
        out.markers.append((bar * plan.bar_len,
                            f"{plan.section_of(bar).name} {plan.chords[bar].name()}"))
    out.tracks[0].markers = list(out.markers)
    smf.write(args.out, out)

    validation = {"bass": bass_problems, "guitar": guitar_problems, "keys": keys_problems}
    llm_note = ("off, every decision from the rules" if args.llm == "off"
                else f"local model at {args.endpoint}")
    if args.plan_md:
        render.plan_sheet(plan, args.plan_md, validation, findings, llm_note,
                          "your played line")
    if args.png:
        try:
            render.piano_roll(plan, bundle, args.png)
        except ImportError:
            print("the piano roll needs matplotlib, which is not installed: "
                  "pip install matplotlib, or leave out --png")
            return 1
    if args.tab or args.print_tab:
        tab = render.ascii_tab(part_objects["bass"].notes, plan.bars, plan.bar_len, fb.BASS)
        if args.tab:
            with open(args.tab, "w") as handle:
                handle.write(tab + "\n")
        if args.print_tab:
            print(tab)

    print(f"band arranger: {plan.bpm:g} bpm, {PC_NAMES[plan.tonic]} {plan.mode}, "
          f"{plan.bars} bars")
    print("sections: " + " | ".join(
        f"{s.name} bars {s.start_bar + 1}-{s.end_bar} ({s.energy:.2f}, {s.driver} drives)"
        for s in plan.sections))
    print("chords:   " + " ".join(f"| {plan.chords[b].name()}" for b in range(plan.bars)) + " |")
    for name in ("bass", "guitar", "keys"):
        count = len(part_objects[name].notes)
        problems = validation[name]
        state = "playable" if not problems else f"{len(problems)} problem(s)"
        print(f"{name:<9}{count:>4} notes  {state}")
        for p in problems[:5]:
            print(f"           - {p}")
    print(f"drums    {len(part_objects['drums'].notes):>4} hits")
    if findings:
        print(f"not competing: {len(findings)} finding(s)")
        for f in findings[:8]:
            print(f"           - {f.rule}: {f.render()}")
    else:
        print("not competing: nothing clashes")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
