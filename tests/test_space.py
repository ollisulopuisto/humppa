"""The shared space: what is sounding at a moment, and what it says about a pitch."""
import unittest

from humppa.fretboard import Note
from humppa.space import Space


def note(pitch, start, dur):
    return Note(pitch=pitch, start=start, dur=dur)


class SpaceTest(unittest.TestCase):
    def test_sounding_finds_overlap_only(self):
        space = Space()
        space.add("bass", [note(40, 0.0, 1.0), note(43, 2.0, 1.0)])
        self.assertEqual(space.sounding(0.5, 0.25), [("bass", 40)])
        self.assertEqual(space.sounding(1.0, 1.0), [])
        self.assertEqual(sorted(space.sounding(0.0, 4.0)), [("bass", 40), ("bass", 43)])

    def test_a_note_is_reported_once_per_window(self):
        space = Space()
        space.add("keys", [note(60, 0.0, 4.0)])
        self.assertEqual(space.sounding(0.0, 4.0), [("keys", 60)])
        self.assertEqual(space.sounding(1.0, 2.0), [("keys", 60)])

    def test_adding_a_part_updates_every_window(self):
        """The space caches answers per window; adding a part must clear them."""
        space = Space()
        space.add("bass", [note(40, 0.0, 4.0)])
        self.assertEqual(space.sounding(0.0, 4.0), [("bass", 40)])
        space.add("keys", [note(64, 0.0, 4.0)])
        self.assertEqual(sorted(space.sounding(0.0, 4.0)), [("bass", 40), ("keys", 64)])

    def test_two_parts_on_the_same_note_are_both_reported(self):
        shared = note(52, 0.0, 2.0)
        space = Space()
        space.add("guitar", [shared])
        space.add("keys", [shared])
        self.assertEqual(sorted(space.sounding(0.0, 2.0)), [("guitar", 52), ("keys", 52)])

    def test_gaps_and_clearance_agree(self):
        space = Space()
        space.add("keys", [note(60, 0.0, 4.0)])
        pitches = [48, 59, 60, 72]
        self.assertEqual(space.gaps(pitches, 0.0, 1.0),
                         [space.clearance(p, 0.0, 1.0) for p in pitches])
        self.assertEqual(space.gaps([59], 0.0, 1.0), [1])
        self.assertEqual(space.gaps([48], 0.0, 1.0), [12])

    def test_choose_prefers_room_then_the_centre(self):
        space = Space()
        space.add("keys", [note(60, 0.0, 4.0)])
        self.assertEqual(space.choose([59, 61, 67], 0.0, 1.0, centre=60), 67)
        self.assertIsNone(space.choose([], 0.0, 1.0))

    def test_empty_space_is_free_everywhere(self):
        space = Space()
        self.assertEqual(space.sounding(0.0, 4.0), [])
        self.assertEqual(space.clearance(60, 0.0, 4.0), 99)


    def test_replacing_a_part_with_nothing_takes_it_out(self):
        """A part the division emptied is not sounding, so the space must forget it."""
        space = Space()
        space.add("keys", [note(64, 0.0, 4.0)])
        space.replace("keys", [])
        self.assertEqual(space.sounding(0.0, 4.0), [])

    def test_replace_takes_the_new_notes(self):
        space = Space()
        space.add("keys", [note(64, 0.0, 4.0)])
        space.replace("keys", [note(67, 0.0, 4.0)])
        self.assertEqual(space.sounding(0.0, 4.0), [("keys", 67)])


if __name__ == "__main__":
    unittest.main()
