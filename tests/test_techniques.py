import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import techniques
from humppa.fretboard import Note

BPM = 96.0


def note(pitch, start, dur, string=0, fret=5, position=5, velocity=90):
    return Note(pitch=pitch, start=start, dur=dur, string=string, fret=fret,
                position=position, velocity=velocity)


def kinds(notes):
    return [(t.kind, round(t.start, 3)) for t in techniques.annotate(notes, BPM)]


class Techniques(unittest.TestCase):
    def test_a_move_that_overlaps_on_one_string_is_a_slide(self):
        # the first note is still sounding when the second one starts: that is
        # what a synth with a legato mode reads as a slide, and what a player
        # would actually do with one finger on one string
        pair = [note(45, 0.0, 1.0, string=0, fret=9), note(43, 0.75, 1.0, string=0, fret=7)]
        self.assertIn("slide", [k for k, _ in kinds(pair)])

    def test_a_two_fret_step_up_in_the_same_hand_is_a_hammer_on(self):
        pair = [note(45, 0.0, 0.5, string=0, fret=5), note(47, 0.5, 0.5, string=0, fret=7)]
        self.assertIn("hammer", [k for k, _ in kinds(pair)])

    def test_a_two_fret_step_down_in_the_same_hand_is_a_pull_off(self):
        pair = [note(47, 0.0, 0.5, string=0, fret=7), note(45, 0.5, 0.5, string=0, fret=5)]
        self.assertIn("pull", [k for k, _ in kinds(pair)])

    def test_a_leap_across_strings_is_not_a_slide(self):
        pair = [note(45, 0.0, 1.0, string=0, fret=5), note(43, 0.75, 1.0, string=1, fret=8)]
        self.assertEqual(kinds(pair), [])

    def test_a_fret_too_far_away_to_reach_without_moving_is_a_shift(self):
        pair = [note(45, 0.0, 0.5, string=0, fret=5, position=5),
                note(50, 0.5, 0.5, string=1, fret=10, position=10)]
        self.assertIn("shift", [k for k, _ in kinds(pair)])

    def test_a_fret_struck_loudly_on_the_beat_is_accented(self):
        loud = [note(45, 0.0, 0.5, velocity=112), note(45, 1.0, 0.5, velocity=80)]
        self.assertEqual([k for k, _ in kinds(loud)], ["accent"])

    def test_nothing_is_invented_for_notes_with_no_placement(self):
        # a keyboard part has no string and no fret; it gets no technique
        bare = [Note(pitch=60, start=0.0, dur=0.5), Note(pitch=62, start=0.25, dur=0.5)]
        self.assertEqual(kinds(bare), [])

    def test_a_note_on_another_string_does_not_hide_the_slide(self):
        # the finger is still on the first string while the other one plays a
        # note; the slide happens anyway, so the pair has to be found across it
        run = [note(45, 0.0, 1.0, string=0, fret=9),
               note(52, 0.5, 0.25, string=1, fret=7),
               note(43, 0.75, 1.0, string=0, fret=7)]
        self.assertIn(("slide", 0.75), kinds(run))

    def test_a_step_after_a_long_pause_on_that_string_is_not_a_hammer(self):
        # the finger left that string long ago, so the two notes are two notes
        # and not one move, however close their frets are
        run = [note(45, 0.0, 0.25, string=0, fret=5),
               note(52, 1.0, 0.25, string=1, fret=7),
               note(47, 4.0, 0.5, string=0, fret=7)]
        self.assertEqual([(k, round(t, 3)) for k, t in kinds(run)], [])

    def test_an_annotation_says_where_it_came_from(self):
        pair = [note(45, 0.0, 1.0, string=0, fret=9), note(43, 0.75, 1.0, string=0, fret=7)]
        slide = next(t for t in techniques.annotate(pair, BPM) if t.kind == "slide")
        self.assertEqual((slide.pitch, slide.start), (43, 0.75))
        self.assertIn("9", slide.detail)
        self.assertIn("7", slide.detail)


if __name__ == "__main__":
    unittest.main()
