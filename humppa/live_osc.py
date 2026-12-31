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
    playing: int = -1       # the slot that is playing, or a negative number


def _notes(values: list) -> list[Note]:
    """AbletonOSC's flat list, five values a note, without the muted ones."""
    return [Note(pitch=int(pitch), start=float(start), dur=float(duration),
                 velocity=int(velocity))
            for pitch, start, duration, velocity, mute
            in zip(*(values[i::5] for i in range(5)), strict=False) if not mute]


class Live:
    def __init__(self, host: str = "127.0.0.1", send_port: int = 11000,
                 reply_port: int = 11001, timeout: float = 2.0):
        self.client = osc.Client(host, send_port, reply_port, timeout)

    def close(self):
        self.client.close()

    # ---- reading ----
    def num_tracks(self) -> int:
        return int(self.client.query("/live/song/get/num_tracks")[0])

    def clip_names(self, tracks: list[int]) -> list[list[str | None]]:
        """Each track's clip names, by slot.

        None is an empty slot, "" a clip nobody named.
        """
        return [args[1:] for args in self.client.ask(
            [("/live/track/get/clips/name", track) for track in tracks])]

    def scale(self) -> scale_mod.ScaleReading:
        """The set's own scale: its root note and the scale name Live reports.

        Live can be in any of two dozen scales, so this returns the name it gave
        as well as the scale humppa could make of it: a set in a scale humppa
        does not know is said out loud rather than arranged in another key.
        """
        try:
            root, name = (args[0] for args in self.client.ask(
                [("/live/song/get/root_note",), ("/live/song/get/scale_name",)]))
            root, name = int(root), str(name)
        except (osc.OscError, IndexError, ValueError):
            return scale_mod.ScaleReading()
        if not 0 <= root < 12:
            return scale_mod.ScaleReading(name=name)
        return scale_mod.ScaleReading(scale=scale_mod.by_name(root, name), name=name)

    def describe(self) -> dict:
        """The whole set, in as many round trips as the answers depend on each other."""
        tempo, numerator, denominator, count = (args[0] for args in self.client.ask([
            ("/live/song/get/tempo",), ("/live/song/get/signature_numerator",),
            ("/live/song/get/signature_denominator",), ("/live/song/get/num_tracks",)]))
        count = int(count)
        read = self.client.ask([(f"/live/track/get/{what}", index)
                                for what in ("name", "playing_slot_index", "clips/name")
                                for index in range(count)])
        named, playing = read[:count], read[count:2 * count]
        slots = [args[1:] for args in read[2 * count:]]
        clips = [(track, slot) for track, names in enumerate(slots)
                 for slot, name in enumerate(names) if name is not None]
        # Live has no notes to give for an audio clip, and never answers for one
        kinds = self.client.ask([("/live/clip/get/is_midi_clip", *clip) for clip in clips])
        clips = [clip for clip, kind in zip(clips, kinds, strict=True) if kind[2]]
        read = self.client.ask([(f"/live/clip/get/{what}", *clip)
                                for what in ("length", "notes") for clip in clips])
        lengths, notes = read[:len(clips)], read[len(clips):]

        tracks = [TrackInfo(index, args[1] if len(args) > 1 else f"track {index}", [],
                            int(now[1]))
                  for index, (args, now) in enumerate(zip(named, playing, strict=True))]
        for (track, slot), length, played in zip(clips, lengths, notes, strict=True):
            tracks[track].clips.append({
                "slot": slot, "name": slots[track][slot], "notes": _notes(played[2:]),
                "length": float(length[2]) if len(length) > 2 else 0.0})
        return {"tempo": float(tempo), "signature": (int(numerator), int(denominator)),
                "tracks": tracks, "scenes": max(map(len, slots), default=0)}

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

    def create_scene(self) -> None:
        self.client.send("/live/song/create_scene", -1)

    def set_track_name(self, track: int, name: str) -> None:
        self.client.send("/live/track/set/name", track, name)
