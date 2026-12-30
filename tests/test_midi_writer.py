"""The MIDI writer: what it puts on disk, read back without the package's reader."""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import smf


def events(path):
    """Walk the file byte by byte: (track, tick, kind, a, b) in file order.

    kind is 'on', 'off', 'tempo' or 'timesig'. This deliberately shares nothing
    with smf.read, so it sees the order the events are actually written in.
    """
    with open(path, "rb") as handle:
        data = handle.read()
    assert data[:4] == b"MThd"
    hlen = struct.unpack(">I", data[4:8])[0]
    _, ntrks, _division = struct.unpack(">HHH", data[8:14])
    pos = 8 + hlen
    out = []
    for index in range(ntrks):
        cid = data[pos:pos + 4]
        clen = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + clen]
        pos += 8 + clen
        assert cid == b"MTrk"
        i, tick, status = 0, 0, 0
        while i < len(body):
            delta = 0
            while True:
                byte = body[i]
                i += 1
                delta = (delta << 7) | (byte & 0x7F)
                if not byte & 0x80:
                    break
            tick += delta
            byte = body[i]
            if byte & 0x80:
                status = byte
                i += 1
            if status == 0xFF:
                mtype = body[i]
                i += 1
                length = 0
                while True:
                    b = body[i]
                    i += 1
                    length = (length << 7) | (b & 0x7F)
                    if not b & 0x80:
                        break
                payload = body[i:i + length]
                i += length
                if mtype == 0x51:
                    out.append((index, tick, "tempo", int.from_bytes(payload, "big"), 0))
                elif mtype == 0x58:
                    out.append((index, tick, "timesig", payload[0], payload[1]))
                continue
            kind = status & 0xF0
            if kind in (0xC0, 0xD0):
                i += 1
                continue
            pitch, velocity = body[i], body[i + 1]
            i += 2
            if kind == 0x90 and velocity > 0:
                out.append((index, tick, "on", pitch, velocity))
            elif kind in (0x80, 0x90):
                out.append((index, tick, "off", pitch, velocity))
    return out


class WriterTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def path(self, name):
        return os.path.join(self.dir, name)

    def write(self, midi, name="out.mid"):
        target = self.path(name)
        smf.write(target, midi)
        return target

    def test_a_note_off_comes_before_a_note_on_at_the_same_tick(self):
        """A retriggered pitch must be released before it is struck again.

        A player that stops a pitch on any note-off cuts the note that just
        started, so at a shared tick the off has to be written first.
        """
        midi = smf.MidiFile(tempo=96.0)
        track = smf.Track(name="bass", channel=0)
        track.notes.append(smf.RawNote(pitch=33, start=11.5, dur=0.5))
        track.notes.append(smf.RawNote(pitch=33, start=12.0, dur=1.0))
        events_ = events(self.write(midi_with(midi, track)))
        at_tick = [e for e in events_ if e[1] == 5760 and e[3] == 33]
        self.assertEqual([e[2] for e in at_tick], ["off", "on"], at_tick)

    def test_tempo_is_written_once_and_in_the_first_track(self):
        midi = smf.MidiFile(tempo=96.0)
        tracks = [smf.Track(name="line", channel=0), smf.Track(name="bass", channel=1)]
        for track in tracks:
            track.notes.append(smf.RawNote(pitch=60, start=0.0, dur=1.0))
        written = [e for e in events(self.write(midi_with(midi, *tracks)))
                   if e[2] == "tempo"]
        self.assertEqual(len(written), 1, written)
        self.assertEqual(written[0][0], 0, "tempo belongs in the first track")
        self.assertEqual(written[0][3], 625000)

    def test_a_time_signature_is_written(self):
        midi = smf.MidiFile(tempo=96.0)
        track = smf.Track(name="line", channel=0)
        track.notes.append(smf.RawNote(pitch=60, start=0.0, dur=1.0))
        signs = [e for e in events(self.write(midi_with(midi, track)))
                 if e[2] == "timesig"]
        self.assertEqual(len(signs), 1, signs)
        self.assertEqual(signs[0][:2], (0, 0), "track 0, tick 0")
        self.assertEqual((signs[0][3], signs[0][4]), (4, 2), "4/4")

    def test_every_track_ends_with_its_own_end_of_track(self):
        midi = smf.MidiFile(tempo=96.0)
        track = smf.Track(name="line", channel=0)
        track.notes.append(smf.RawNote(pitch=60, start=0.0, dur=1.0))
        with open(self.write(midi_with(midi, track)), "rb") as handle:
            raw = handle.read()
        self.assertEqual(raw.count(b"\xff\x2f\x00"), 1)


def midi_with(midi, *tracks):
    midi.tracks = list(tracks)
    return midi


if __name__ == "__main__":
    unittest.main()
