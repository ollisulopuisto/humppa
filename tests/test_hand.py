import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb


class HandModel(unittest.TestCase):
    def test_fingers_are_one_per_fret(self):
        self.assertEqual(fb.BASS.finger_for(5, 5), 1)
        self.assertEqual(fb.BASS.finger_for(8, 5), 4)
        self.assertEqual(fb.BASS.finger_for(0, 5), 0)

    def test_pitch_string_fret_agree(self):
        for board in (fb.BASS, fb.GUITAR):
            for string in board.strings():
                for fret in range(0, 13):
                    pitch = board.tuning[string] + fret
                    for cand in board.placements(pitch, fb.HandState(5), 1.0, 96):
                        self.assertEqual(board.tuning[cand.string] + cand.fret, pitch)

    def test_a_held_note_freezes_the_hand_and_its_string(self):
        held = fb.Note(pitch=38, start=0.0, dur=2.0, string=2, fret=0, finger=0, position=5)
        state = fb.HandState(position=5, held=(held,))
        for cand in fb.BASS.menu(range(28, 52), state, 0.5, 96):
            self.assertNotEqual(cand.string, 2, "that string is ringing")
            self.assertNotEqual(cand.pitch, 38, "that note is already sounding")
            self.assertEqual(cand.position, 5, "the hand cannot move while holding")

    def test_with_no_time_to_move_the_hand_stays_put(self):
        for cand in fb.BASS.placements(45, fb.HandState(5), 0.0, 96):
            self.assertTrue(cand.fret == 0 or 5 <= cand.fret <= 8)
            self.assertEqual(cand.shift, 0)

    def test_validate_catches_a_wrong_finger(self):
        bad = [fb.Note(pitch=43, start=0.0, dur=1.0, string=2, fret=5, finger=3, position=5)]
        self.assertTrue(fb.validate(fb.BASS, bad, 96))

    def test_validate_catches_two_notes_on_one_string(self):
        bad = [fb.Note(pitch=38, start=0.0, dur=2.0, string=2, fret=0, finger=0, position=5),
               fb.Note(pitch=43, start=1.0, dur=1.0, string=2, fret=5, finger=1, position=5)]
        self.assertTrue(any("string" in p for p in fb.validate(fb.BASS, bad, 96)))

    def test_validate_accepts_a_barre(self):
        shape = [fb.Note(pitch=45, start=0.0, dur=1.0, string=0, fret=5, finger=1, position=5),
                 fb.Note(pitch=52, start=0.0, dur=1.0, string=1, fret=7, finger=3, position=5),
                 fb.Note(pitch=57, start=0.0, dur=1.0, string=2, fret=7, finger=3, position=5)]
        self.assertEqual(fb.validate(fb.GUITAR, shape, 96), [])


if __name__ == "__main__":
    unittest.main()
