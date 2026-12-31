"""Reading the open Live set and writing clips back, through AbletonOSC."""
from __future__ import annotations

from dataclasses import dataclass

from . import osc
from . import scale as scale_mod
from .fretboard import Note


@dataclass
class TrackInfo:
    index: int
    name: str
    clips: list[dict]


class Live:
    def __init__(self, host: str = "127.0.0.1", send_port: int = 11000,
                 reply_port: int = 11001, timeout: float = 2.0):
        self.client = osc.Client(host, send_port, reply_port, timeout)

    def close(self):
        self.client.close()

    # ---- reading ----
    def tempo(self) -> float:
        return float(self.client.query("/live/song/get/tempo")[0])

    def signature(self) -> tuple[int, int]:
        numerator = int(self.client.query("/live/song/get/signature_numerator")[0])
        denominator = int(self.client.query("/live/song/get/signature_denominator")[0])
        return numerator, denominator

    def num_tracks(self) -> int:
        return int(self.client.query("/live/song/get/num_tracks")[0])

    def track_name(self, index: int) -> str:
        args = self.client.query("/live/track/get/name", index)
        return args[1] if len(args) > 1 else f"track {index}"

    def clip_names(self, index: int) -> list[str | None]:
        """Each slot's clip name: None is an empty slot, "" a clip nobody named."""
        args = self.client.query("/live/track/get/clips/name", index)
        return list(args[1:])

    def clip_notes(self, track: int, clip: int) -> list[Note]:
        args = self.client.query("/live/clip/get/notes", track, clip)
        values = args[2:] if len(args) > 2 else []
        notes = []
        for i in range(0, len(values) - 4, 5):
            pitch, start, duration, velocity, mute = values[i:i + 5]
            if mute:
                continue
            notes.append(Note(pitch=int(pitch), start=float(start), dur=float(duration),
                              velocity=int(velocity)))
        return notes

    def is_midi_clip(self, track: int, clip: int) -> bool:
        """Live has no notes to give for an audio clip, and never answers for one."""
        return bool(self.client.query("/live/clip/get/is_midi_clip", track, clip)[2])

    def clip_length(self, track: int, clip: int) -> float:
        args = self.client.query("/live/clip/get/length", track, clip)
        return float(args[2]) if len(args) > 2 else 0.0

    def scale(self) -> scale_mod.ScaleReading:
        """The set's own scale: its root note and the scale name Live reports.

        Live can be in any of two dozen scales, so this returns the name it gave
        as well as the scale humppa could make of it: a set in a scale humppa
        does not know is said out loud rather than arranged in another key.
        """
        try:
            root = int(self.client.query("/live/song/get/root_note")[0])
            name = str(self.client.query("/live/song/get/scale_name")[0])
        except (osc.OscError, IndexError, ValueError):
            return scale_mod.ScaleReading()
        if not 0 <= root < 12:
            return scale_mod.ScaleReading(name=name)
        return scale_mod.ScaleReading(scale=scale_mod.by_name(root, name), name=name)

    def describe(self) -> dict:
        tracks = []
        for index in range(self.num_tracks()):
            names = self.clip_names(index)
            clips = []
            for slot, name in enumerate(names):
                if name is None or not self.is_midi_clip(index, slot):
                    continue
                notes = self.clip_notes(index, slot)
                clips.append({"slot": slot, "name": name, "notes": notes,
                              "length": self.clip_length(index, slot)})
            tracks.append(TrackInfo(index, self.track_name(index), clips))
        numerator, denominator = self.signature()
        return {"tempo": self.tempo(), "signature": (numerator, denominator),
                "tracks": tracks}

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

    def fire(self, track: int, slot: int) -> None:
        self.client.send("/live/clip_slot/fire", track, slot)

    def create_midi_track(self, index: int = -1) -> None:
        self.client.send("/live/song/create_midi_track", int(index))

    def set_track_name(self, track: int, name: str) -> None:
        self.client.send("/live/track/set/name", track, name)
