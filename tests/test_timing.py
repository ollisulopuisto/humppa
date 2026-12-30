"""Cymbals that stay out of the line's way, and a part that can sit a hair off the grid."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import drummap, feel, parts
from humppa.fretboard import Note
from humppa.harmony import Chord
from humppa.plan import Plan, build_sections
from humppa.styles import style_for

BARS = 4
BAR_LEN = 4.0
BPM = 96.0
GM = drummap.GM
CRASH, RIDE = GM.note_for("crash"), GM.note_for("ride")
HAT, OPEN_HAT = GM.note_for("hat"), GM.note_for("open_hat")


def line_around(pitch):
    """A sung line that sits where the test needs it."""
    return [Note(pitch=pitch + (i % 3) - 1, start=i * 0.5, dur=0.5)
            for i in range(BARS * 8)]


def drum_part(line, energy=0.9, style="rock"):
    sections = build_sections(BARS)
    for section in sections:
        section.energy = energy
    plan = Plan(bpm=BPM, bar_len=BAR_LEN, bars=BARS, tonic=9, mode="minor",
                sections=sections, chords=[Chord(9, "m")] * BARS)
    return plan, parts.drums_part(plan, style_for("drum-kit", style), GM, line=line)


def pitches(part):
    return {note.pitch for note in part.notes}


class Cymbals(unittest.TestCase):
    def test_a_high_line_gets_a_ride_instead_of_a_crash(self):
        # a crash sits on top of everything; a line that is already up there
        # gets the ride, which stays under it
        _plan, part = drum_part(line_around(78))
        self.assertIn(RIDE, pitches(part))
        self.assertNotIn(CRASH, pitches(part))

    def test_a_low_line_keeps_the_crash(self):
        _plan, part = drum_part(line_around(50))
        self.assertIn(CRASH, pitches(part))

    def test_a_high_line_keeps_the_hats_closed(self):
        # an open hat rings on into the melody; the closed hat does not
        _plan, part = drum_part(line_around(78))
        self.assertNotIn(OPEN_HAT, pitches(part))
        self.assertIn(HAT, pitches(part))

    def test_with_no_line_at_all_the_crash_stays(self):
        _plan, part = drum_part(None)
        self.assertIn(CRASH, pitches(part))

    def test_the_choice_is_written_down(self):
        plan, _part = drum_part(line_around(78))
        cymbal = [d for d in plan.decisions if d.kind == "cymbal"]
        self.assertTrue(cymbal)
        self.assertIn("ride", cymbal[0].choice.lower())


class Microtiming(unittest.TestCase):
    def test_an_offset_moves_every_note_and_nothing_else(self):
        notes = [Note(pitch=36, start=0.0, dur=0.25, velocity=104),
                 Note(pitch=38, start=1.0, dur=0.25, velocity=96)]
        moved = feel.offset(notes, -0.02)
        # the first note is already at the start of the piece, so it stays
        # there; everything after it moves
        self.assertEqual([round(n.start, 4) for n in moved], [0.0, 0.98])
        self.assertEqual([n.dur for n in moved], [0.25, 0.25])
        self.assertEqual([n.velocity for n in moved], [104, 96])

    def test_an_offset_of_zero_changes_nothing(self):
        notes = [Note(pitch=36, start=0.5, dur=0.25)]
        self.assertEqual(feel.offset(notes, 0.0), notes)

    def test_a_negative_offset_does_not_put_a_note_before_the_piece(self):
        notes = [Note(pitch=36, start=0.0, dur=0.25)]
        self.assertEqual(feel.offset(notes, -0.02)[0].start, 0.0)


if __name__ == "__main__":
    unittest.main()
