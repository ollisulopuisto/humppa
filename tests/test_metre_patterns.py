"""The patterns are the metre's, not four-four's.

A pattern is a set of places inside a bar, and the patterns here were written in
four-four: the bass on 0, 1.5, 2 and 3.5, the guitar on the beat, the kit's kick
on 1 and 3. In a three-beat bar the beat 3.5 falls past the line, and in a 6/8 or
7/8 bar the band plays four beats and then leaves the rest of the bar empty.

So in any metre other than four-four the band plays the metre's pulses: 3/4 on
0, 1, 2; 6/8 on its two groups of three eighths (0 and 1.5 in quarter-note
beats); 7/8 on 0, 1 and 2 (2+2+3). The style still decides the sound; the metre
decides where the bar is.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, meter, smf

KICK, SNARE, HAT = 36, 38, 42
NEAR = 0.05     # the kit sits a hair off the grid, by design
BARS = 8


def write_line(path, bar_len, signature, bars=BARS):
    track = smf.Track(name="Line", channel=3)
    for bar in range(bars):
        for index, offset in enumerate((0.0, 1.0, 2.0)):
            if offset >= bar_len:
                continue
            track.notes.append(smf.RawNote(69 + index % 3, bar * bar_len + offset,
                                           0.5, 96, 3))
    smf.write(path, smf.MidiFile(ppq=480, tempo=104.0, tracks=[track],
                                 signature=signature))


class Metre(unittest.TestCase):
    def arrange(self, bar_len, signature, name):
        directory = tempfile.mkdtemp()
        source = os.path.join(directory, name)
        write_line(source, bar_len, signature)
        out = os.path.join(directory, "band.mid")
        code = cli.main(["--in", source, "--out", out])
        self.assertEqual(code, 0)
        midi = smf.read(out)
        return {track.name.lower(): track for track in midi.tracks}

    def in_bar(self, track, bar, bar_len):
        return [n for n in track.notes
                if bar * bar_len - 1e-6 <= n.start < (bar + 1) * bar_len - 1e-6]

    def test_the_pulses_of_each_metre(self):
        self.assertEqual(meter.pulses(4.0, 4, 4), [0.0, 1.0, 2.0, 3.0])
        self.assertEqual(meter.pulses(3.0, 3, 4), [0.0, 1.0, 2.0])
        self.assertEqual(meter.pulses(3.0, 6, 8), [0.0, 1.5])
        self.assertEqual(meter.pulses(3.5, 7, 8), [0.0, 1.0, 2.0])
        self.assertEqual(meter.pulses(5.0, 5, 4), [0.0, 1.0, 2.0, 3.0, 4.0])

    def test_six_eight_has_a_kick_on_both_of_its_pulses(self):
        tracks = self.arrange(3.0, (6, 8), "six-eight.mid")
        drums = tracks["drums"]
        for bar in range(1, BARS - 1):          # the fill bar is its own business
            kicks = [n.start - bar * 3.0 for n in self.in_bar(drums, bar, 3.0)
                     if n.pitch == KICK]
            self.assertTrue(any(abs(beat - 1.5) < NEAR for beat in kicks),
                            f"bar {bar + 1}: no kick on the second pulse ({kicks})")
            snares = [n.start - bar * 3.0 for n in self.in_bar(drums, bar, 3.0)
                      if n.pitch == SNARE]
            self.assertTrue(all(beat > 1.5 - NEAR for beat in snares),
                            f"bar {bar + 1}: the backbeat is not on the second pulse")

    def test_seven_eight_is_two_two_three_not_four_and_a_half(self):
        tracks = self.arrange(3.5, (7, 8), "seven-eight.mid")
        drums = tracks["drums"]
        for bar in range(1, BARS - 1):
            inside = self.in_bar(drums, bar, 3.5)
            kicks = [n.start - bar * 3.5 for n in inside if n.pitch == KICK]
            self.assertTrue(any(abs(beat - 2.0) < NEAR for beat in kicks),
                            f"bar {bar + 1}: the 2+2+3 grouping has no kick on 2 ({kicks})")
            hats = [n for n in inside if n.pitch == HAT]
            self.assertGreaterEqual(len(hats), 6,
                                    f"bar {bar + 1}: {len(hats)} hats in a seven-eighth bar")
            self.assertTrue(max(n.start - bar * 3.5 for n in hats) > 2.5,
                            f"bar {bar + 1}: the hats stop before the last group")

    def test_three_four_puts_the_bass_on_the_three_beats(self):
        tracks = self.arrange(3.0, (3, 4), "three-four.mid")
        bass = tracks["bass"]
        for bar in range(1, BARS - 1):
            onsets = {round(n.start - bar * 3.0, 3) for n in self.in_bar(bass, bar, 3.0)}
            self.assertTrue(onsets, f"bar {bar + 1}: the bass wrote nothing")
            self.assertTrue(all(onset < 3.0 for onset in onsets))
            self.assertGreaterEqual(len(onsets), 2,
                                    f"bar {bar + 1}: the bass has one attack in three beats")

    def test_the_guitar_and_the_keys_stay_inside_a_three_beat_bar(self):
        tracks = self.arrange(3.0, (3, 4), "three-four-parts.mid")
        for name in ("guitar", "keys"):
            for bar in range(BARS):
                for note in self.in_bar(tracks[name], bar, 3.0):
                    self.assertLess(note.start - bar * 3.0, 3.0,
                                    f"{name} bar {bar + 1}: an attack past the bar line")
