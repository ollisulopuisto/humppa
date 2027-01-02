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

from humppa import band, cli, meter, smf
from humppa import fretboard as fb
from humppa.arrange import make_plan
from humppa.parts.shared import _metre_bass

KICK, SNARE, HAT = 36, 38, 42
NEAR = 0.05     # the kit sits a hair off the grid, by design
BARS = 8


def fb_note(pitch, start, dur, velocity=96):
    return fb.Note(pitch=pitch, start=start, dur=dur, velocity=velocity)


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

    def test_pulses_are_the_denominators_beat_not_always_a_quarter(self):
        """3/2 is three half notes, so its pulses are 0, 2 and 4 quarter notes."""
        self.assertEqual(meter.pulses(6.0, 3, 2), [0.0, 2.0, 4.0])
        self.assertEqual(meter.pulses(1.5, 6, 16), [0.0, 0.25, 0.5, 0.75, 1.0, 1.25])
        self.assertEqual(meter.pulses(4.5, 9, 8), [0.0, 1.5, 3.0])
        self.assertEqual(meter.pulses(6.0, 12, 8), [0.0, 1.5, 3.0, 4.5])

    def test_the_band_path_is_metre_aware_too(self):
        """The device's band button goes through arrange_band, not the file path."""
        from humppa import band as bandmod
        line = [fb_note(pitch=69 + index % 3, start=bar * 4.5 + index, dur=0.5)
                for bar in range(8) for index in range(3)]
        arranged = bandmod.arrange_band(line, 104.0, 4.5, 8, metre=(9, 8))
        drums = arranged.parts["drums"].part.notes
        for bar in range(1, 7):
            inside = [n for n in drums
                      if bar * 4.5 - 1e-6 <= n.start < (bar + 1) * 4.5 - 1e-6]
            kicks = [n.start - bar * 4.5 for n in inside if n.pitch == KICK]
            self.assertTrue(any(abs(beat - 3.0) < NEAR for beat in kicks),
                            f"bar {bar + 1}: 9/8 has no kick on its third pulse ({kicks})")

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


class OneBassNoteAtATime(unittest.TestCase):
    """The fifth rang to the end of the bar, under the approach note after it."""

    METRES = ((3, 4), (5, 4), (7, 8), (6, 8), (9, 8), (3, 2), (5, 8), (2, 4), (3, 8))

    def line(self, bar_len):
        return [fb_note(69 + bar % 3, bar * bar_len, bar_len / 2) for bar in range(4)]

    def test_no_bass_note_rings_into_the_next(self):
        for metre in self.METRES:
            with self.subTest(metre):
                bar_len = metre[0] * 4.0 / metre[1]
                plan = make_plan(self.line(bar_len), 104.0, bar_len, 4, metre=metre)
                pattern = _metre_bass(plan)
                self.assertTrue(pattern)
                ends = [start for start, _dur, _role in pattern[1:]] + [bar_len]
                for (start, dur, _role), end in zip(pattern, ends, strict=True):
                    self.assertGreater(dur, 0)
                    self.assertLessEqual(start + dur, end + 1e-9)

    def test_the_line_on_the_neck_is_playable(self):
        for metre in ((3, 4), (7, 8)):
            bar_len = metre[0] * 4.0 / metre[1]
            for take in range(len(band.TAKES)):
                with self.subTest(metre=metre, take=take):
                    played = band.arrange_band(self.line(bar_len), 104.0, bar_len, 4,
                                               metre=metre, take=take, humanise=0)
                    self.assertEqual(fb.validate(fb.BASS, played.notes("bass"), 104.0), [])
