"""The instrument model has to know the whole neck, and bring a stray note to it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb
from humppa import instruments, physics
from humppa.fretboard import Note

BPM = 96.0


def notes(*pitches):
    return [Note(pitch=p, start=i * 1.0, dur=0.5, velocity=96)
            for i, p in enumerate(pitches)]


class Neck(unittest.TestCase):
    def test_the_bass_model_covers_the_whole_neck(self):
        # a bassist plays up the neck, and a model that stops at the twelfth
        # fret forces the line out of the register it was played in
        bass = instruments.INSTRUMENTS["electric-bass"]
        self.assertGreaterEqual(bass.hi, fb.BASS.tuning[-1] + fb.BASS.max_fret)

    def test_the_guitar_model_covers_the_whole_neck(self):
        guitar = instruments.INSTRUMENTS["electric-guitar"]
        self.assertGreaterEqual(guitar.hi, fb.GUITAR.tuning[-1] + fb.GUITAR.max_fret)

    def test_the_bottom_of_the_neck_is_the_lowest_string(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        self.assertEqual(bass.lo, fb.BASS.tuning[0])


class Reshape(unittest.TestCase):
    def test_a_note_above_the_neck_comes_down_an_octave(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        shaped = physics.apply(notes(70), bass, BPM)
        self.assertEqual([n.pitch for n in shaped], [58])
        self.assertEqual(physics.check(shaped, bass, BPM), [])

    def test_a_note_below_the_neck_comes_up_an_octave(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        shaped = physics.apply(notes(16), bass, BPM)
        self.assertEqual([n.pitch for n in shaped], [28])

    def test_a_note_inside_the_neck_is_left_where_it_is(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        shaped = physics.apply(notes(40, 52, 63), bass, BPM)
        self.assertEqual([n.pitch for n in shaped], [40, 52, 63])

    def test_a_reshaped_note_still_says_where_it_came_from(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        shaped = physics.apply(notes(70), bass, BPM)
        self.assertEqual(shaped[0].source, "code")

    def test_a_range_narrower_than_an_octave_does_not_spin_forever(self):
        # every instrument here is wider than an octave, so this is a trap for
        # later rather than a bug now: an octave loop cannot reach a range
        # narrower than twelve semitones
        from humppa import physics as ph
        self.assertEqual(ph.into_range(70, 60, 64), 64)
        # an octave up from 50 is 62, which fits: the octave is the answer when
        # it can be, and the edge is the answer when it cannot
        self.assertEqual(ph.into_range(50, 60, 64), 62)
        self.assertEqual(ph.into_range(62, 60, 64), 62)

    def test_every_note_of_a_chord_is_brought_into_range(self):
        piano = instruments.INSTRUMENTS["piano"]
        shaped = physics.apply(notes(10, 12), piano, BPM)
        for note in shaped:
            self.assertGreaterEqual(note.pitch, piano.lo)
            self.assertLessEqual(note.pitch, piano.hi)


if __name__ == "__main__":
    unittest.main()
