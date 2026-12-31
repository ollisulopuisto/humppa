"""The set's scale, not just major or minor.

Live holds any of two dozen scales and humppa used to read two of them: a set in
D Dorian was silently ignored and the key guessed from the notes, which is how a
Dorian bass ends up with a Bb in it. A scale is a set of notes, so the chords
come from the scale's own steps, and that works for the modes, harmonic and
melodic minor, whole tone and the pentatonics alike.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port

from humppa import arrange, harmony, scale
from humppa.live_osc import Live


def names(pool):
    return {chord.name() for chord in pool}


# Ableton's own table: MUSICAL_MODES in its Push remote script, which is
# where Live keeps the intervals for the names its runtime docstring lists.
ABLETONS_OWN = {
    "Major": (0, 2, 4, 5, 7, 9, 11),
    "Minor": (0, 2, 3, 5, 7, 8, 10),
    "Dorian": (0, 2, 3, 5, 7, 9, 10),
    "Mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "Lydian": (0, 2, 4, 6, 7, 9, 11),
    "Phrygian": (0, 1, 3, 5, 7, 8, 10),
    "Locrian": (0, 1, 3, 5, 6, 8, 10),
    "Diminished": (0, 1, 3, 4, 6, 7, 9, 10),
    "Whole-half": (0, 2, 3, 5, 6, 8, 9, 11),
    "Whole Tone": (0, 2, 4, 6, 8, 10),
    "Minor Blues": (0, 3, 5, 6, 7, 10),
    "Minor Pentatonic": (0, 3, 5, 7, 10),
    "Major Pentatonic": (0, 2, 4, 7, 9),
    "Harmonic Minor": (0, 2, 3, 5, 7, 8, 11),
    "Melodic Minor": (0, 2, 3, 5, 7, 9, 11),
    "Super Locrian": (0, 1, 3, 4, 6, 8, 10),
    "Bhairav": (0, 1, 4, 5, 7, 8, 11),
    "Hungarian Minor": (0, 2, 3, 6, 7, 8, 11),
    "Minor Gypsy": (0, 1, 4, 5, 7, 8, 10),
    "Hirajoshi": (0, 2, 3, 7, 8),
    "In-Sen": (0, 1, 5, 7, 10),
    "Iwato": (0, 1, 5, 6, 10),
    "Kumoi": (0, 2, 3, 7, 9),
    "Pelog": (0, 1, 3, 4, 7, 8),
    "8-Tone Spanish": (0, 1, 3, 4, 5, 6, 8, 10),
}


class TheScaleItself(unittest.TestCase):
    def test_the_intervals_are_abletons_own(self):
        for name, steps in ABLETONS_OWN.items():
            got = scale.by_name(0, name)
            self.assertIsNotNone(got, f"{name} is a scale Live offers")
            self.assertEqual(got.steps, steps, f"{name} has the wrong intervals")
            self.assertEqual(got.steps[0], 0, f"{name} starts on its root")
            self.assertEqual(list(got.steps), sorted(set(got.steps)),
                             f"{name}'s intervals are in order and unique")

    def test_the_two_diminished_scales_are_not_swapped(self):
        """Ableton's "Diminished" is the half-whole scale, not the whole-half one."""
        self.assertEqual(scale.by_name(0, "Diminished").steps,
                         (0, 1, 3, 4, 6, 7, 9, 10))
        self.assertEqual(scale.by_name(0, "Whole-half").steps,
                         (0, 2, 3, 5, 6, 8, 9, 11))
        self.assertEqual(scale.by_name(0, "Half-whole Dim.").steps,
                         scale.by_name(0, "Diminished").steps)
        self.assertEqual(scale.by_name(0, "Whole-half Dim.").steps,
                         scale.by_name(0, "Whole-half").steps)

    def test_a_live_scale_we_cannot_source_is_not_guessed(self):
        """Live lists these; nobody has given us their intervals, so we say so."""
        for name in ("Pelog Selisir", "Pelog Tembung", "Messiaen 3", "Messiaen 7"):
            self.assertIsNone(scale.by_name(0, name),
                              f"{name} was invented rather than sourced")

    def test_a_scale_is_a_set_of_notes(self):
        dorian = scale.by_name(2, "dorian")
        self.assertEqual(dorian.pcs, (2, 4, 5, 7, 9, 11, 0))
        self.assertEqual(dorian.name, "Dorian")

    def test_intervals_that_are_not_a_scale_are_refused(self):
        for bad in ((), (2, 4, 5), (0, 0, 4), (0, 2, 12), (0, 4, 7, 7)):
            self.assertIsNone(scale.from_intervals(0, bad), f"{bad} is not a scale")

    def test_an_unknown_name_is_unknown(self):
        self.assertIsNone(scale.by_name(0, "Klingon"))


class TheChordsOfAScale(unittest.TestCase):
    def test_dorian_gets_the_chords_of_its_own_steps(self):
        """D Dorian is C major from its second degree, and the chords say so."""
        pool, why = harmony.scale_pool(scale.by_name(2, "Dorian"))
        self.assertEqual(names(pool), {"Dm", "Em", "F", "G", "Am", "Bdim", "C"})
        self.assertIn("steps", why)

    def test_phrygian_gets_the_chords_of_its_own_steps(self):
        pool, _ = harmony.scale_pool(scale.by_name(4, "Phrygian"))
        self.assertEqual(names(pool), {"Em", "F", "G", "Am", "Bdim", "C", "Dm"})

    def test_whole_tone_makes_augmented_chords(self):
        pool, _ = harmony.scale_pool(scale.by_name(0, "Whole Tone"))
        self.assertEqual({chord.quality for chord in pool}, {"aug"})
        self.assertEqual(len(pool), 6)

    def test_harmonic_minor_has_the_major_dominant(self):
        """The raised seventh is the point of the scale: E major, not E minor."""
        pool = harmony.scale_pool(scale.by_name(9, "Harmonic Minor"))[0]
        quality = {chord.root: chord.quality for chord in pool}
        self.assertEqual(quality[4], "", "the dominant of A harmonic minor is E major")
        self.assertEqual(quality[8], "dim", "the raised seventh makes a diminished vii")
        self.assertNotIn("Em", names(pool))

    def test_major_and_minor_are_left_exactly_as_they_were(self):
        """The demo is in A minor, and its chords must not move."""
        for name, mode in (("Major", "major"), ("Minor", "minor")):
            got = harmony.scale_pool(scale.by_name(9, name))[0]
            self.assertEqual([chord.name() for chord in got],
                             [chord.name() for chord in harmony.chord_pool(9, mode)])

    def test_a_five_note_scale_borrows_its_parent_and_says_so(self):
        """A pentatonic makes no triads of its own, so the parent scale's are used."""
        pool, why = harmony.scale_pool(scale.by_name(9, "Minor Pentatonic"))
        self.assertIn("Am", names(pool))
        self.assertTrue(pool)
        self.assertIn("pentatonic", why.lower())


class TheSetSaysWhichScale(unittest.TestCase):
    def setUp(self):
        self.send, self.reply = free_udp_port(), free_udp_port()
        self.live = FakeLive(self.send)

    def tearDown(self):
        self.live.stop()

    def client(self):
        return Live(send_port=self.send, reply_port=self.reply, timeout=0.4)

    def test_a_dorian_set_is_read_as_dorian(self):
        self.live.root_note, self.live.scale_name = 2, "Dorian"
        reading = self.client().describe()["scale"]
        self.assertEqual(reading.scale.pcs, (2, 4, 5, 7, 9, 11, 0))
        self.assertEqual(reading.name, "Dorian")

    def test_a_scale_humppa_does_not_know_is_said_out_loud(self):
        self.live.root_note, self.live.scale_name = 2, "Klingon"
        reading = self.client().describe()["scale"]
        self.assertIsNone(reading.scale)
        self.assertEqual(reading.name, "Klingon")
        self.assertIn("Klingon", reading.note())

    def test_a_dorian_set_does_not_get_a_bflat_in_the_bass(self):
        """The bug he heard: the key was guessed, so a Dorian bar got a Bb chord."""
        dorian = scale.by_name(2, "Dorian")
        line = [arrange.fb.Note(pitch=p, start=float(bar * 4), dur=4.0, velocity=96)
                for bar, p in enumerate([62, 65, 69, 67, 62, 65, 69, 62])]
        plan = arrange.make_plan(line, 96.0, 4.0, 8, scale=dorian)
        allowed = set(dorian.pcs)
        for chord in list(plan.chords) + [h for h in plan.halves if h is not None]:
            self.assertTrue(set(chord.pcs) <= allowed,
                            f"{chord.name()} has a note outside D Dorian")
        self.assertEqual(plan.mode, "dorian")

    def test_the_plan_says_where_the_scale_came_from(self):
        dorian = scale.by_name(2, "Dorian")
        line = [arrange.fb.Note(pitch=62, start=0.0, dur=4.0, velocity=96)]
        plan = arrange.make_plan(line, 96.0, 4.0, 1, scale=dorian)
        said = " ".join(decision.render() for decision in plan.decisions)
        self.assertIn("Dorian", said)


if __name__ == "__main__":
    unittest.main()
