"""A small Standard MIDI File reader and writer. No dependencies."""
from __future__ import annotations

import math
import os
import struct
from dataclasses import dataclass, field
from itertools import pairwise


@dataclass
class RawNote:
    pitch: int
    start: float      # beats
    dur: float        # beats
    velocity: int = 90
    channel: int = 0


@dataclass
class Track:
    name: str = ""
    channel: int = 0
    program: int | None = None
    notes: list[RawNote] = field(default_factory=list)
    markers: list[tuple[float, str]] = field(default_factory=list)
    # controller and key-switch messages, as a beat and the bytes to send; the
    # profile that made them decided what they mean, this only writes them
    controls: list[tuple[float, bytes]] = field(default_factory=list)
    drum: bool = False


@dataclass
class MidiFile:
    ppq: int = 480
    tempo: float = 120.0
    signature: tuple[int, int] = (4, 4)
    tracks: list[Track] = field(default_factory=list)
    markers: list[tuple[float, str]] = field(default_factory=list)

    @property
    def length_beats(self) -> float:
        end = 0.0
        for t in self.tracks:
            for n in t.notes:
                end = max(end, n.start + n.dur)
        return end


def _varint(value: int) -> bytes:
    value = max(value, 0)
    out = bytearray([value & 0x7F])
    value >>= 7
    while value:
        out.insert(0, 0x80 | (value & 0x7F))
        value >>= 7
    return bytes(out)


def _read_varint(data: bytes, i: int) -> tuple[int, int]:
    value = 0
    while True:
        if i >= len(data):
            raise ValueError("truncated event")
        byte = data[i]
        i += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, i


# A MIDI file from anywhere can be a memory bomb: a 64 MB file is not a
# performance, and nothing this arranger writes comes close. The size is checked
# before the bytes are read, so the refusal costs nothing either.
MAX_BYTES = 32 * 1024 * 1024


def read(path: str) -> MidiFile:
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise ValueError(f"file is {size} bytes, more than the {MAX_BYTES} this "
                         f"reader accepts")
    with open(path, "rb") as handle:
        data = handle.read()
    # A file from anywhere is untrusted input: everything below either reads it
    # or refuses it with a ValueError. Nothing here may raise a struct.error, an
    # IndexError or a ZeroDivisionError at whoever handed us the file.
    if len(data) < 14 or data[:4] != b"MThd":
        raise ValueError("not a MIDI file (no MThd header)")
    hlen = struct.unpack(">I", data[4:8])[0]
    _fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
    if hlen < 6 or 8 + hlen > len(data):
        raise ValueError(f"not a MIDI file (header claims {hlen} bytes)")
    if division & 0x8000:
        raise ValueError("SMPTE time division is not supported")
    if division == 0:
        raise ValueError("time division is zero")
    midi = MidiFile(ppq=division)
    pos = 8 + hlen

    first_tempo = None
    for _ in range(ntrks):
        if pos + 8 > len(data):
            raise ValueError(f"truncated chunk header at byte {pos}")
        cid = data[pos:pos + 4]
        clen = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        if pos + 8 + clen > len(data):
            raise ValueError(f"chunk claims {clen} bytes but only "
                             f"{len(data) - pos - 8} are left in the file")
        body = data[pos + 8:pos + 8 + clen]
        pos += 8 + clen
        if cid != b"MTrk":
            continue

        track = Track()
        tick = 0
        i = 0
        status = 0
        open_notes: dict[tuple[int, int], list[tuple[int, int]]] = {}
        while i < len(body):
            delta, i = _read_varint(body, i)
            tick += delta
            if i >= len(body):
                break
            byte = body[i]
            if byte & 0x80:
                status = byte
                i += 1
            if status == 0xFF:
                if i >= len(body):
                    raise ValueError("a meta event with no type byte at the end "
                                     "of the track")
                mtype = body[i]
                i += 1
                length, i = _read_varint(body, i)
                if i + length > len(body):
                    raise ValueError("truncated meta event")
                payload = body[i:i + length]
                i += length
                if mtype == 0x51 and length == 3 and first_tempo is None:
                    usec = int.from_bytes(payload, "big")
                    if usec <= 0:
                        raise ValueError(f"tempo event says {usec} microseconds "
                                         f"per beat, which is not a tempo")
                    first_tempo = 60_000_000 / usec
                elif mtype == 0x58 and length >= 2 and midi.signature == (4, 4):
                    midi.signature = (payload[0], 2 ** payload[1])
                elif mtype == 0x03:
                    track.name = payload.decode("latin-1").strip("\x00")
                elif mtype in (0x06, 0x01):
                    text = payload.decode("latin-1").strip("\x00")
                    if text:
                        track.markers.append((tick / division, text))
                        midi.markers.append((tick / division, text))
                continue
            if status in (0xF0, 0xF7):
                length, i = _read_varint(body, i)
                i += length
                continue

            kind = status & 0xF0
            channel = status & 0x0F
            if kind in (0xC0, 0xD0):
                i += 1
                continue
            if i + 1 >= len(body):
                raise ValueError("truncated event")
            note = body[i]
            velocity = body[i + 1]
            i += 2
            if kind == 0x90 and velocity > 0:
                open_notes.setdefault((channel, note), []).append((tick, velocity))
            elif kind in (0x80, 0x90):
                stack = open_notes.get((channel, note))
                if stack:
                    start_tick, vel = stack.pop(0)
                    track.notes.append(RawNote(
                        pitch=note,
                        start=start_tick / division,
                        dur=max(1, tick - start_tick) / division,
                        velocity=vel,
                        channel=channel,
                    ))
            if not track.name and channel == 9:
                track.drum = True
        track.notes.sort(key=lambda n: (n.start, n.pitch))
        if track.notes and all(n.channel == 9 for n in track.notes):
            track.drum = True
            track.channel = 9
        midi.tracks.append(track)

    midi.tempo = first_tempo or 120.0
    return midi


def write(path: str, midi: MidiFile) -> None:
    ppq = midi.ppq
    chunks = []
    for index, track in enumerate(midi.tracks):
        events: list[tuple[int, int, bytes]] = []
        # Tempo and time signature belong to the first track of a format-1 file;
        # repeating the tempo in every track gives some importers duplicates.
        if index == 0:
            usec = int(60_000_000 / midi.tempo)
            events.append((0, 0, b"\xff\x51\x03" + usec.to_bytes(3, "big")))
            numerator, denominator = midi.signature
            power = round(math.log2(denominator)) if denominator else 2
            events.append((0, 1, b"\xff\x58\x04" +
                           bytes([numerator & 0x7F, max(0, power) & 0x7F, 24, 8])))
        if track.name:
            raw = track.name.encode("latin-1", "replace")
            events.append((0, 2, b"\xff\x03" + _varint(len(raw)) + raw))
        for beat, payload in track.controls:
            if beat < 0:
                # a message before the first beat moves everything after it,
                # because the delta times are relative: refuse it here too, not
                # only where a profile is read
                raise ValueError(f"{track.name}: a control at beat {beat:g} is before "
                                 f"the piece starts")
            events.append((round(beat * ppq), 5, payload))
        for beat, text in track.markers:
            raw = text.encode("latin-1", "replace")
            events.append((round(beat * ppq), 3,
                           b"\xff\x06" + _varint(len(raw)) + raw))
        channel = 9 if track.drum else track.channel
        if track.program is not None and not track.drum:
            events.append((0, 4, bytes([0xC0 | channel, track.program & 0x7F])))
        for n in track.notes:
            start = round(n.start * ppq)
            end = round((n.start + n.dur) * ppq)
            # At one tick the off is written before the on: a retriggered pitch
            # has to be released before it is struck again, or a player that
            # stops the pitch on any note-off cuts the note that just started.
            events.append((max(start + 1, end), 6,
                           bytes([0x80 | channel, n.pitch & 0x7F, 0x40])))
            events.append((start, 7, bytes([0x90 | channel, n.pitch & 0x7F,
                                            max(1, min(127, n.velocity))])))
        events.sort(key=lambda e: (e[0], e[1]))
        body = bytearray()
        last = 0
        for tick, _, payload in events:
            body += _varint(tick - last)
            body += payload
            last = tick
        body += _varint(0) + b"\xff\x2f\x00"
        chunks.append(b"MTrk" + struct.pack(">I", len(body)) + bytes(body))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), ppq)
    with open(path, "wb") as fh:
        fh.write(header)
        for chunk in chunks:
            fh.write(chunk)


def melody_line(midi: MidiFile) -> list[RawNote]:
    """Reduce a played file to one line: the top note of each onset."""
    notes = [n for t in midi.tracks for n in t.notes if not t.drum]
    if not notes:
        return []
    notes.sort(key=lambda n: (round(n.start, 4), -n.pitch))
    line: list[RawNote] = []
    for n in notes:
        if line and abs(line[-1].start - n.start) < 1e-4:
            continue
        line.append(RawNote(pitch=n.pitch, start=n.start, dur=n.dur,
                            velocity=n.velocity, channel=n.channel))
    line.sort(key=lambda n: n.start)
    for a, b in pairwise(line):
        if a.start + a.dur > b.start:
            a.dur = max(0.05, b.start - a.start)
    return line
