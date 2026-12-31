"""Reading the open Live set and writing clips back, through AbletonOSC."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import pairwise

from . import osc
from . import scale as scale_mod
from .fretboard import Note

# What is asked about the song and about every track, in the order it is read.
SONG = ("tempo", "signature_numerator", "signature_denominator", "num_tracks",
        "root_note", "scale_name")
TRACK = ("name", "playing_slot_index", "has_midi_input", "clips/name", "clips/length")

# Beats per slice of a clip, and the range AbletonOSC itself uses for a whole one.
SLICE = 16
FIRST_BEAT, LAST_BEAT = -8192, 8192


@dataclass
class TrackInfo:
    index: int
    name: str
    clips: list[dict]
    playing: int = -1       # the slot that is playing, or a negative number
    slots: list = field(default_factory=list)   # clip names; None is an empty slot


def _notes(values: list) -> list[Note]:
    """AbletonOSC's flat list, five values a note, without the muted ones."""
    return [Note(pitch=int(pitch), start=float(start), dur=float(duration),
                 velocity=int(velocity))
            for pitch, start, duration, velocity, mute
            in zip(*(values[i::5] for i in range(5)), strict=False) if not mute]


def _track(index: int, name: list, playing: list, midi: list, names: list,
           lengths: list) -> TrackInfo:
    # Live has no notes to give for an audio clip, and never answers for one
    clips = [{"track": index, "slot": slot, "name": clip, "length": float(length)}
             for slot, (clip, length) in enumerate(zip(names, lengths, strict=True))
             if clip is not None and midi[0]]
    return TrackInfo(index, name[0], clips, int(playing[0]), names)


def _scale(root: list | None, name: list | None) -> scale_mod.ScaleReading:
    """The set's own scale: its root note and the scale name Live reports.

    Live can be in any of two dozen scales, so this returns the name it gave
    as well as the scale humppa could make of it: a set in a scale humppa
    does not know is said out loud rather than arranged in another key.
    """
    if not root or not name:
        return scale_mod.ScaleReading()
    pitch, name = int(root[0]), str(name[0])
    if not 0 <= pitch < 12:
        return scale_mod.ScaleReading(name=name)
    return scale_mod.ScaleReading(scale=scale_mod.by_name(pitch, name), name=name)


class Live:
    def __init__(self, host: str = "127.0.0.1", send_port: int = 11000,
                 reply_port: int = 11001, timeout: float = 2.0):
        self.client = osc.Client(host, send_port, reply_port, timeout)

    def close(self):
        self.client.close()

    # ---- reading ----
    def num_tracks(self) -> int:
        return int(self.client.query("/live/song/get/num_tracks")[0])

    def describe(self) -> dict:
        """The whole set in two round trips: the song, then its tracks.

        The clips come without their notes, which are most of the traffic and
        are wanted for one track; `read_notes` fetches them.
        """
        song = self.client.ask([(f"/live/song/get/{what}",) for what in SONG],
                               optional=("/live/song/get/root_note",
                                         "/live/song/get/scale_name"))
        tempo, numerator, denominator, count = (args[0] for args in song[:4])
        count = int(count)
        read = self.client.ask([(f"/live/track/get/{what}", index)
                                for what in TRACK for index in range(count)])
        columns = [[args[1:] for args in read[at * count:(at + 1) * count]]
                   for at in range(len(TRACK))]
        tracks = [_track(index, *row) for index, row in enumerate(zip(*columns, strict=True))]
        return {"tempo": float(tempo), "signature": (int(numerator), int(denominator)),
                "tracks": tracks, "scenes": max((len(t.slots) for t in tracks), default=0),
                "scale": _scale(*song[4:])}

    def read_notes(self, clips: list[dict]) -> list[dict]:
        """Fill in the notes of these clips, together.

        Live's answer has to fit one datagram, 9216 bytes on macOS or some 430
        notes, and one that does not is never sent. So a clip is asked for in
        slices, the outer two open-ended: a clip can hold notes outside its loop.
        """
        questions, owners = [], []
        for clip in clips:
            clip["notes"] = []
            cuts = [FIRST_BEAT, *range(SLICE, math.ceil(clip["length"]), SLICE), LAST_BEAT]
            for start, end in pairwise(cuts):
                questions.append(("/live/clip/get/notes", clip["track"], clip["slot"],
                                  0, 127, start, end - start))
                owners.append(clip)
        answers = self.client.ask(questions, echo=2, batch=osc.BIG_ANSWERS)
        for clip, args in zip(owners, answers, strict=True):
            clip["notes"].extend(_notes(args[2:]))
        return clips

    # ---- writing ----
    def create_clip(self, track: int, slot: int, length: float) -> None:
        self.client.send("/live/clip_slot/create_clip", track, slot, float(length))

    def add_notes(self, track: int, slot: int, notes: list[Note],
                  chunk_size: int = 100) -> None:
        # Chunk writes so large clips stay well under the UDP datagram limit.
        for offset in range(0, len(notes), chunk_size):
            flat: list = [track, slot]
            for note in notes[offset:offset + chunk_size]:
                flat.extend([int(note.pitch), float(note.start), float(note.dur),
                             int(note.velocity), 0])
            self.client.send("/live/clip/add/notes", *flat)

    def set_clip_name(self, track: int, slot: int, name: str) -> None:
        self.client.send("/live/clip/set/name", track, slot, name)

    def fire(self, track: int, slot: int) -> None:
        self.client.send("/live/clip_slot/fire", track, slot)

    def create_midi_track(self, index: int = -1) -> None:
        self.client.send("/live/song/create_midi_track", int(index))

    def create_scene(self) -> None:
        self.client.send("/live/song/create_scene", -1)

    def set_track_name(self, track: int, name: str) -> None:
        self.client.send("/live/track/set/name", track, name)
