"""python3 -m humppa live ... : read the open Live set and write a part into it."""
from __future__ import annotations

import argparse
import json
import time

from . import arrange
from . import band as bandmod
from .instruments import ORDER, ROLES, instrument_for, registration
from .live_osc import Live, TrackInfo
from .osc import OscError
from .styles import styles_for

MAX_CREATE = 8      # tracks or scenes a write may add to the set


def _refuse(args, message: str, code: int = 1) -> int:
    """Say why nothing was written, in the form the caller reads."""
    print(json.dumps({"ok": False, "error": message}) if args.json else message)
    return code


def _slot_and_take(args, song: dict, targets: list[int],
                   known: set[str]) -> tuple[int, int]:
    """Where this press writes, and which take it is, both counted from zero.

    A take's clip carries its name, so the `known` names in the slots passed
    over are the takes there are; a clip somebody else made is not one.
    """
    slot = first = args.slot - 1
    lists = [_slots(song, track) for track in targets]
    if args.next_slot:
        slot = _next_free_slot(lists, first)
    if args.take is not None:
        return slot, args.take - 1
    return slot, sum(any(_taken(names, passed) and names[passed] in known for names in lists)
                     for passed in range(first, slot))


def _source_clip(track: TrackInfo, slot: int | None) -> dict | None:
    """The one clip that is the line: the slot asked for, the one playing, or the first.

    Every clip in a track starts at beat zero, so reading them all together
    would play the takes on top of each other.
    """
    clips = {clip["slot"]: clip for clip in track.clips if clip["notes"]}
    if slot is not None:
        return clips.get(slot - 1)
    return clips.get(track.playing) or next(iter(clips.values()), None)


def _source(track: TrackInfo, clip: dict) -> dict:
    return {"index": track.index + 1, "name": track.name, "slot": clip["slot"] + 1,
            "notes": len(clip["notes"])}


def _ensure_scene(live: Live, scenes: int, slot: int) -> None:
    """A slot past the last scene does not exist until the scene does."""
    for _ in range(scenes, slot + 1):
        live.create_scene()


def _ensure_tracks(live: Live, have: int, needed: int, max_create: int = MAX_CREATE) -> int:
    """Create missing MIDI tracks at the end of the set; return the new count."""
    missing = needed - have
    if missing <= 0:
        return have
    if missing > max_create:
        return have
    for _ in range(missing):
        live.create_midi_track(-1)
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        count = live.num_tracks()
        if count >= needed:
            return count
        time.sleep(0.05)
    return live.num_tracks()


def _taken(names: list[str | None], slot: int) -> bool:
    """Is there a clip in this slot? An unnamed one is still a clip."""
    return slot < len(names) and names[slot] is not None


def _slots(song: dict, track: int) -> list[str | None]:
    """The track's slots as the set was read; a track added since has none taken."""
    return song["tracks"][track].slots if track < len(song["tracks"]) else []


def _next_free_slot(lists: list[list[str | None]], start_slot: int) -> int:
    """First 0-based clip slot at or after start_slot that is empty on all tracks."""
    slot = start_slot
    while any(_taken(names, slot) for names in lists):
        slot += 1
    return slot


def _print_tracks(song: dict) -> None:
    tempo = song["tempo"]
    numerator, denominator = song["signature"]
    print(f"Live: {tempo:g} bpm, {numerator}/{denominator}, "
          f"{len(song['tracks'])} tracks")
    for track in song["tracks"]:
        clips = ", ".join(f"slot {c['slot'] + 1}: {len(c['notes'])} notes "
                          f"({c['length']:g} beats)" for c in track.clips) or "empty"
        print(f"  [{track.index + 1}] {track.name} — {clips}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="humppa live",
        description="Read MIDI tracks out of the open Live set and write a new part back "
                    "through AbletonOSC. Rules only, no model.")
    parser.add_argument("--list", action="store_true", help="show what Live has")
    parser.add_argument("--role", choices=[*list(ROLES), "band"], default="harmony",
                        help="one role, or band for the whole band at once")
    parser.add_argument("--registration", default=None,
                        help="which drawbar set the organ is pulled out to: "
                             "full (default) or jazz")
    parser.add_argument("--instrument", default=None,
                        help="one of: " + ", ".join(ORDER))
    parser.add_argument("--from-track", type=int, default=None,
                        help="1-based track to read (default: first track with notes)")
    parser.add_argument("--from-slot", type=int, default=None,
                        help="1-based clip to read on that track (default: the one "
                             "playing, or the first with notes)")
    parser.add_argument("--to-track", type=int, default=None,
                        help="1-based track to write into (default: the source track + 1)")
    parser.add_argument("--slot", type=int, default=1, help="1-based clip slot (default 1)")
    parser.add_argument("--name", default=None, help="name for the new clip/track")
    parser.add_argument("--fire", action="store_true", help="launch the new clip")
    parser.add_argument("--overwrite", action="store_true", help="replace a clip in that slot")
    parser.add_argument("--next-slot", action="store_true",
                        help="advance to the first empty clip slot instead of refusing")
    parser.add_argument("--take", type=int, default=None,
                        help="1-based: which way to play it (default: one more than "
                             "the takes --next-slot passes over)")
    parser.add_argument("--dry-run", action="store_true", help="arrange but write nothing")
    parser.add_argument("--style", default=None,
                        help="playing style, e.g. heavy, sparse, comp, pad, walking")
    parser.add_argument("--swing", type=float, default=0.0,
                        help="0 to 1: how much the offbeat eighths lean late")
    parser.add_argument("--feel", choices=["flat", "sections"], default="flat",
                        help="flat plays every bar the same; sections plays a "
                             "loud one tight and a quiet one loose")
    parser.add_argument("--humanise", type=float, default=0.12,
                        help="0 to 1: timing drift and velocity curve")
    parser.add_argument("--slides", action="store_true",
                        help="let the bass slide into some of its notes; the two notes "
                             "overlap, for a synth that plays legato")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--explore", choices=["mild", "adventurous", "wild"], default=None,
                        help="harmonic exploration level: mild adds modal mixture, "
                             "adventurous adds chromatic mediants and the Neapolitan, "
                             "wild adds augmented sixths, tritone substitutions and "
                             "secondary dominants")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--send-port", type=int, default=11000)
    parser.add_argument("--reply-port", type=int, default=11001)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        live = Live(args.host, args.send_port, args.reply_port)
    except OscError as exc:
        return _refuse(args, str(exc), code=2)

    try:
        song = live.describe()
        if args.list:
            live.read_notes([clip for track in song["tracks"] for clip in track.clips])
            if args.json:
                print(json.dumps(_jsonable(song)))
            else:
                _print_tracks(song)
            return 0

        source = None
        if args.from_track is not None:
            index = args.from_track - 1
            if not 0 <= index < len(song["tracks"]):
                return _refuse(args, f"no track {args.from_track}")
            source = song["tracks"][index]
            live.read_notes(source.clips)
        else:
            live.read_notes([clip for track in song["tracks"] for clip in track.clips])
            source = next((t for t in song["tracks"] if any(c["notes"] for c in t.clips)), None)
        if source is None or not any(c["notes"] for c in source.clips):
            return _refuse(args, "no MIDI notes to read; put a clip on a track first")
        clip = _source_clip(source, args.from_slot)
        if clip is None:
            return _refuse(args, f"no MIDI notes in slot {args.from_slot} of "
                                 f"track {source.index + 1}")
        if args.slot < 1:
            return _refuse(args, f"invalid slot {args.slot}: clip slots start at 1")
        if args.take is not None and args.take < 1:
            return _refuse(args, f"invalid take {args.take}: takes start at 1")
        if args.slot > song["scenes"] + MAX_CREATE:
            return _refuse(args, f"slot {args.slot} is far past the set's last scene, "
                                 f"{song['scenes']}")
        notes, length = clip["notes"], clip["length"]
        line = arrange.melody_of(notes)

        reading = song["scale"]
        song_scale = reading.scale
        # a bar is as wide as the set says, in quarter-note beats, the same way
        # the file path reads a signature: 6/8 is three, 7/8 is three and a half
        numerator, denominator = song["signature"]
        bar_len = numerator * 4.0 / denominator
        bars = arrange.bars_for(length or max(n.start + n.dur for n in notes), bar_len)
        if args.role == "band":
            return _write_band(args, live, song, source, clip, line, bars, bar_len,
                               song_scale)

        instrument = instrument_for(args.role, args.instrument)
        if args.registration:
            instrument = registration(instrument, args.registration)
        # the README's default is the track after the source, and it is not
        # clamped to the tracks the set already has: a set with one track gets a
        # new one, instead of the write landing on the line it arranged around
        target = (args.to_track - 1) if args.to_track is not None else source.index + 1
        ways = styles_for(instrument.slug)
        slot, take = _slot_and_take(args, song, [target], {way.name for way in ways})
        style = args.style
        if style is None:
            style = ways[take % len(ways)].slug if ways else None
        plan, part, problems, findings, used_style = arrange.arrange_for_role(
            line, song["tempo"], bar_len, bars, args.role, instrument,
            existing=notes, seed=args.seed, style=style,
            swing=args.swing, humanise=args.humanise,
            tonic=song_scale.root if song_scale else None,
            mode=song_scale.mode if song_scale else None,
            metre=(numerator, denominator), scale=song_scale,
            feel_sections=args.feel == "sections", loops=True,
            explore=args.explore, bass_slides=args.slides)
        if reading.note():
            plan.log(reading.note())

        have_tracks = len(song["tracks"])
        would_create = []
        if target >= have_tracks:
            if args.dry_run:
                # nothing is created in a dry run, so count what a real one would
                would_create = list(range(have_tracks + 1, target + 2))
                have_tracks = target + 1
            else:
                have_tracks = _ensure_tracks(live, have_tracks, target + 1)
        if not 0 <= target < have_tracks:
            message = (f"no target track {target + 1}; the set has "
                       f"{len(song['tracks'])} track(s)")
            return _refuse(args, message)
        occupied = _taken(_slots(song, target), slot)

        summary = {
            "ok": True, "role": args.role, "instrument": instrument.name,
            "source": _source(source, clip),
            "bars": bars, "notes": len(part.notes), "style": used_style.slug,
            "chords": [c.name() for c in plan.chords],
            "problems": problems, "clashes": [f.render() for f in findings],
            "written": None, "would_create": would_create,
        }
        if args.json:
            pass
        else:
            print(f"read {len(notes)} notes from [{source.index + 1}] {source.name}, "
                  f"slot {clip['slot'] + 1}, "
                  f"{bars} bars of {bar_len:g}/4 at {song['tempo']:g} bpm")
            print(f"{args.role} / {instrument.name} / {used_style.name}: "
                  f"{len(part.notes)} notes")
            print(f"load this on the track: {instrument.live_hint}")
            print("chords: " + " ".join("| " + c.name() for c in plan.chords) + " |")
            print(f"playability problems: {len(problems)}, clashes with the source: "
                  f"{len(findings)}")
            for item in problems[:5]:
                print("  - " + item)
            for finding in findings[:5]:
                print("  - " + finding.render())

        if args.dry_run:
            if args.json:
                print(json.dumps(summary))
            else:
                for track in would_create:
                    print(f"would create track {track}")
                print("dry run, nothing written")
            return 0
        if occupied and not args.overwrite:
            message = (f"slot {args.slot} on track {target + 1} already has a clip; "
                       f"pick another --slot or pass --overwrite")
            return _refuse(args, message)
        if occupied and args.overwrite:
            live.client.send("/live/clip_slot/delete_clip", target, slot)

        _ensure_scene(live, song["scenes"], slot)
        live.create_clip(target, slot, bars * bar_len)
        live.add_notes(target, slot, part.notes)
        live.set_clip_name(target, slot, used_style.name)
        if args.name:
            live.set_track_name(target, args.name)
        elif target != source.index:
            live.set_track_name(target, f"{args.role}: {instrument.name}")
        if args.fire:
            live.fire(target, slot)
        summary["written"] = {"track": target + 1, "slot": slot + 1}
        if args.json:
            print(json.dumps(summary))
        else:
            print(f"wrote {len(part.notes)} notes into track {target + 1}, "
                  f"slot {slot + 1}")
        return 0
    except OscError as exc:
        return _refuse(args, str(exc), code=2)
    finally:
        live.close()


def _write_band(args, live, song, source, clip, line, bars, bar_len, song_scale):
    """Arrange every part and write them to their own tracks, or nothing at all.

    All the slots are checked before anything is written: half a band in a Live
    set is worse than none, because the other half is now in the way.
    """
    notes = clip["notes"]
    numerator, denominator = song["signature"]
    # Get the roles needed for this take - including extra roles like strings, brass, percussion
    # that are not in the basic BAND tuple
    roles = list(bandmod.BAND)
    take_idx = args.take if args.take is not None else 0
    take = bandmod.TAKES[take_idx]
    # Include extra roles that this take needs
    extra_roles = [role for role in ("strings", "brass", "percussion")
                   if role in take.styles]
    roles.extend(extra_roles)
    first = (args.to_track - 1) if args.to_track else source.index + 1
    targets = [first + offset for offset in range(len(roles))]
    slot, take_idx = _slot_and_take(args, song, targets,
                                {take.name for take in bandmod.TAKES})
    arranged = bandmod.arrange_band(
        line, song["tempo"], bar_len, bars,
        tonic=song_scale.root if song_scale else None,
        mode=song_scale.mode if song_scale else None,
        seed=args.seed, swing=args.swing, humanise=args.humanise,
        metre=(numerator, denominator), scale=song_scale,
        feel_sections=args.feel == "sections", take=take_idx, loops=True,
        explore=args.explore, bass_slides=args.slides)
    have_tracks = len(song["tracks"])
    would_create = []
    if targets[0] > source.index and targets[-1] >= have_tracks:
        if args.dry_run:
            would_create = list(range(have_tracks + 1, targets[-1] + 2))
            have_tracks = targets[-1] + 1
        else:
            have_tracks = _ensure_tracks(live, have_tracks, targets[-1] + 1)
    if targets[0] <= source.index or targets[-1] >= have_tracks:
        message = (f"band mode needs {len(roles)} tracks of its own starting at track "
                   f"{first + 1}; the set has {have_tracks}. Add MIDI tracks, "
                   f"or pass --to-track with the first one to use")
        return _refuse(args, message)
    if args.dry_run:
        summary = {"ok": True, "role": "band", "take": arranged.take.name,
                   "bars": bars, "written": None,
                   "parts": [{"role": role, "instrument": arranged.parts[role].instrument.name,
                              "notes": len(arranged.parts[role].part.notes),
                              "track": track + 1, "slot": slot + 1}
                             for role, track in zip(roles, targets, strict=False)],
                   "clashes": [f.render() for f in arranged.findings],
                   "chords": [c.name() for c in arranged.plan.chords],
                   "would_create": would_create}
        if args.json:
            print(json.dumps(summary))
        else:
            for item in summary["parts"]:
                print(f"  {item['role']:8} {item['instrument']:16} "
                      f"{item['notes']:4} notes -> track {item['track']}")
            for track in would_create:
                print(f"would create track {track}")
            print("dry run, nothing written")
        return 0
    taken = [track + 1 for track in targets if _taken(_slots(song, track), slot)]
    if taken and not args.overwrite:
        message = (f"slot {args.slot} already has a clip on track(s) "
                   f"{', '.join(str(t) for t in taken)}; pick another --slot "
                   f"or pass --overwrite")
        return _refuse(args, message)

    _ensure_scene(live, song["scenes"], slot)
    written = []
    for role, track in zip(roles, targets, strict=False):
        if track + 1 in taken:
            live.client.send("/live/clip_slot/delete_clip", track, slot)
        item = arranged.parts[role]
        live.create_clip(track, slot, bars * bar_len)
        live.add_notes(track, slot, item.part.notes)
        live.set_clip_name(track, slot, arranged.take.name)
        live.set_track_name(track, f"{role}: {item.instrument.name}")
        if args.fire:
            live.fire(track, slot)
        written.append({"role": role, "instrument": item.instrument.name,
                        "notes": len(item.part.notes), "track": track + 1,
                        "slot": slot + 1})

    summary = {"ok": True, "role": "band", "take": arranged.take.name,
               "source": _source(source, clip),
               "bars": bars,
               "parts": written, "written": written,
               "clashes": [f.render() for f in arranged.findings],
               "chords": [c.name() for c in arranged.plan.chords]}
    if args.json:
        print(json.dumps(summary))
    else:
        print(f"read {len(notes)} notes from [{source.index + 1}] {source.name}, "
                  f"slot {clip['slot'] + 1}, "
              f"{bars} bars of {bar_len:g}/4 at {song['tempo']:g} bpm")
        print(f"take: {arranged.take.name}, {arranged.take.note}")
        for item in written:
            print(f"  {item['role']:8} {item['instrument']:16} "
                  f"{item['notes']:4} notes -> track {item['track']}")
        print(f"clashes: {len(arranged.findings)}")
    return 0


def _jsonable(song: dict) -> dict:
    return {"ok": True, "tempo": song["tempo"], "signature": list(song["signature"]),
            "tracks": [{"index": t.index, "name": t.name,
                        "clips": [{"slot": c["slot"], "name": c["name"],
                                   "length": c["length"], "notes": len(c["notes"])}
                                  for c in t.clips]} for t in song["tracks"]]}


if __name__ == "__main__":
    raise SystemExit(main())
