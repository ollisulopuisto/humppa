import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb, harmony, positions, voicing
from humppa.fretboard import Note

PROGRESSION = ["Am7", "Dm7", "G7", "Cmaj7", "Fmaj7", "E7", "Am7", "Am7"]


class Voicing(unittest.TestCase):
    def progression(self, lo=48, hi=84, voices=4):
        previous = None
        for name in PROGRESSION:
            chord = harmony.parse_chord(name)
            current = voicing.lead(previous, chord, lo, hi, voices)
            yield chord, previous, current
            previous = current

    def test_every_voice_moves_less_than_a_fourth(self):
        for chord, previous, current in self.progression():
            for step in voicing.motion(previous, current):
                self.assertLessEqual(step, 5, chord.name())

    def test_common_tones_stay_put(self):
        for chord, previous, current in self.progression():
            if not previous:
                continue
            shared = {p % 12 for p in previous} & set(chord.pcs)
            if shared:
                kept = [p for p in current if p % 12 in shared]
                self.assertTrue(kept, f"nothing held over into {chord.name()}")

    def test_voicings_stay_in_range_and_keep_their_voices(self):
        for chord, previous, current in self.progression(52, 79, 4):
            self.assertTrue(all(52 <= p <= 79 for p in current), chord.name())
            self.assertGreaterEqual(len(current), 3, chord.name())
            self.assertEqual(len(current), len(set(current)), chord.name())

    def test_the_first_chord_is_a_root_voicing(self):
        chord = harmony.parse_chord("Am7")
        first = voicing.lead(None, chord, 48, 84, 4)
        self.assertIn(chord.root, {p % 12 for p in first})


class Positions(unittest.TestCase):
    def line(self, pitches, step=1.0):
        return [(i * step, step * 0.5, pitch) for i, pitch in enumerate(pitches)]

    def notes(self, placements, step=1.0, dur=0.5):
        return [c.note(i * step, dur) for i, c in enumerate(placements)
                if c is not None]

    def test_an_awkward_line_is_planned_without_breaking_the_hand(self):
        pitches = [33, 45, 35, 43, 31, 40, 33, 45, 36, 44]
        placements = positions.plan(self.line(pitches), fb.BASS, 96)
        self.assertTrue(all(p is not None for p in placements))
        self.assertEqual(fb.validate(fb.BASS, self.notes(placements), 96), [])

    def test_every_planned_move_fits_the_time(self):
        pitches = [28, 43, 29, 45, 31, 40, 33, 45, 28, 43, 35, 47]
        events = self.line(pitches, 0.5)
        placements = positions.plan(events, fb.BASS, 120)
        notes = self.notes(placements, step=0.5, dur=events[0][1])
        self.assertEqual(fb.validate(fb.BASS, notes, 120), [])

    def test_an_unreachable_note_is_left_out_rather_than_faked(self):
        events = [(0.0, 0.4, 28), (0.25, 0.4, 55), (0.5, 0.4, 30)]
        placements = positions.plan(events, fb.BASS, 200)
        self.assertIsNone(placements[1])

    def test_a_phrase_stays_in_one_position_when_it_can(self):
        pitches = [33, 35, 36, 38, 35, 33]
        placements = positions.plan(self.line(pitches), fb.BASS, 96)
        self.assertEqual(len({p.position for p in placements}), 1)


if __name__ == "__main__":
    unittest.main()
