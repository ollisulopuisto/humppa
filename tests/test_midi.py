import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import smf


class Midi(unittest.TestCase):
    def test_roundtrip(self):
        midi = smf.MidiFile(ppq=480, tempo=103.5)
        track = smf.Track(name="Bass", channel=0, program=33)
        track.notes.append(smf.RawNote(33, 0.0, 1.5, 90, 0))
        track.notes.append(smf.RawNote(40, 1.5, 0.5, 84, 0))
        track.markers.append((0.0, "Am"))
        midi.tracks.append(track)
        path = os.path.join(tempfile.mkdtemp(), "x.mid")
        smf.write(path, midi)
        back = smf.read(path)
        self.assertAlmostEqual(back.tempo, 103.5, places=1)
        self.assertEqual(len(back.tracks[0].notes), 2)
        self.assertAlmostEqual(back.tracks[0].notes[1].start, 1.5, places=3)
        self.assertEqual(back.tracks[0].notes[0].pitch, 33)
        self.assertEqual(back.markers[0][1], "Am")

    def test_melody_line_takes_the_top_note(self):
        midi = smf.MidiFile()
        track = smf.Track(name="X")
        track.notes = [smf.RawNote(60, 0.0, 1.0), smf.RawNote(67, 0.0, 1.0),
                       smf.RawNote(62, 1.0, 1.0)]
        midi.tracks.append(track)
        line = smf.melody_line(midi)
        self.assertEqual([n.pitch for n in line], [67, 62])


if __name__ == "__main__":
    unittest.main()
