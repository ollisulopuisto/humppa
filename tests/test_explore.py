"""Exploration pools: each level widens the chord vocabulary, an unknown
level falls back to the diatonic pool, and no exploration changes nothing."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa.explore import (
    LEVELS,
    augmented_sixth_pool,
    borrowed_pool,
    chromatic_mediant_pool,
    neapolitan_pool,
    pool_for,
    secondary_dominants_pool,
    tritone_sub_pool,
)
from humppa.harmony import chord_pool

TONIC = 0   # C
MODE = "major"


def names(pool):
    return {chord.name() for chord in pool}


class ExplorePoolTest(unittest.TestCase):
    """Each named pool, the level ordering, and the unknown-level fallback."""

    def pool_names(self, builder):
        return names(builder(TONIC, MODE))

    def test_every_pool_is_a_superset_of_the_diatonic_pool(self):
        base = names(chord_pool(TONIC, MODE))
        for builder in (borrowed_pool, chromatic_mediant_pool, neapolitan_pool,
                        augmented_sixth_pool, tritone_sub_pool,
                        secondary_dominants_pool):
            with self.subTest(builder=builder.__name__):
                self.assertTrue(base <= self.pool_names(builder))

    def test_borrowed_pool_adds_parallel_mixture(self):
        got = self.pool_names(borrowed_pool)
        for chord in ("Ab", "Eb", "Fm", "Bb"):
            self.assertIn(chord, got)

    def test_chromatic_mediant_pool_adds_mediants(self):
        got = self.pool_names(chromatic_mediant_pool)
        for chord in ("Ab", "E", "Ebm", "F#dim"):
            self.assertIn(chord, got)

    def test_neapolitan_pool_adds_bII(self):
        got = self.pool_names(neapolitan_pool)
        self.assertIn("C#", got)

    def test_augmented_sixth_pool_adds_italian_and_dominant(self):
        got = self.pool_names(augmented_sixth_pool)
        self.assertIn("Ab7", got)
        self.assertIn("G7", got)

    def test_tritone_sub_pool_adds_sub_and_ninth(self):
        got = self.pool_names(tritone_sub_pool)
        self.assertIn("C#7", got)
        self.assertIn("C#9", got)

    def test_secondary_dominants_pool_adds_v7_of_each_diatonic(self):
        got = self.pool_names(secondary_dominants_pool)
        for chord in ("G7", "A7", "B7", "C7", "D7", "E7", "F#7"):
            self.assertIn(chord, got)

    def test_levels_are_strict_supersets_mild_adventurous_wild(self):
        mild = names(pool_for(TONIC, MODE, "mild"))
        adventurous = names(pool_for(TONIC, MODE, "adventurous"))
        wild = names(pool_for(TONIC, MODE, "wild"))
        self.assertTrue(mild <= adventurous <= wild)
        # each step really adds something
        self.assertLess(len(mild), len(adventurous))
        self.assertLess(len(adventurous), len(wild))

    def test_unknown_level_falls_back_to_diatonic(self):
        self.assertEqual(
            names(pool_for(TONIC, MODE, "bogus")),
            names(chord_pool(TONIC, MODE)),
        )
        self.assertEqual(
            names(pool_for(TONIC, MODE, "")),
            names(chord_pool(TONIC, MODE)),
        )

    def test_minor_mode_still_widens(self):
        minor = names(pool_for(9, "minor", "wild"))
        base = names(chord_pool(9, "minor"))
        self.assertTrue(base <= minor)
        self.assertLess(len(base), len(minor))

    def test_no_exploration_changes_nothing(self):
        # pool_for with no level (off) is the plain diatonic + rock pool.
        self.assertEqual(
            names(pool_for(TONIC, MODE, "off")),
            names(chord_pool(TONIC, MODE)),
        )
        # every level exists in LEVELS
        self.assertEqual(set(LEVELS), {"mild", "adventurous", "wild"})


if __name__ == "__main__":
    unittest.main()
