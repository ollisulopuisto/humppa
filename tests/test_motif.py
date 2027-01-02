"""The hook is the bar that comes back, and its rhythm can be quoted in a gap."""
import os
import sys
import unittest
from itertools import pairwise

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))

from lines import LINES

from humppa import fretboard as fb
from humppa.motif import Hook, find_hook, rhythm_fit

BAR = 4.0
HOOK = ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 1.0, 4), (2.5, 1.5, -1))
OTHER = ((0.0, 1.0, 0), (1.5, 0.5, 3), (2.0, 2.0, 5))


def bar_of(figure, bar, root=60, bar_len=BAR, late=0.0):
    return [fb.Note(pitch=root + interval, start=bar * bar_len + onset + late, dur=dur)
            for onset, dur, interval in figure]


def hook_of(*rhythm):
    return Hook(bar=0, notes=tuple((onset, dur, 0) for onset, dur in rhythm),
                occurrences=(0,))


class FindHook(unittest.TestCase):
    def test_a_transposed_repeat_is_the_hook(self):
        line = (bar_of(HOOK, 0) + bar_of(OTHER, 1) + bar_of(HOOK, 2, root=65)
                + bar_of(((0.0, 2.0, 0), (2.0, 2.0, 1)), 3))
        hook = find_hook(line, 4, BAR)
        self.assertEqual((hook.bar, hook.occurrences), (0, (0, 2)))
        self.assertEqual(hook.notes, HOOK)

    def test_the_most_repeated_bar_beats_an_earlier_one(self):
        line = (bar_of(HOOK, 0) + bar_of(OTHER, 1) + bar_of(HOOK, 2)
                + bar_of(OTHER, 3) + bar_of(OTHER, 4))
        self.assertEqual(find_hook(line, 5, BAR).occurrences, (1, 3, 4))

    def test_a_tie_goes_to_the_earliest_bar(self):
        line = (bar_of(OTHER, 0) + bar_of(HOOK, 1) + bar_of(HOOK, 2)
                + bar_of(OTHER, 3))
        self.assertEqual(find_hook(line, 4, BAR).occurrences, (0, 3))

    def test_the_same_rhythm_on_another_contour_is_not_a_repeat(self):
        upside_down = tuple((onset, dur, -interval) for onset, dur, interval in HOOK)
        hook = find_hook(bar_of(HOOK, 0) + bar_of(upside_down, 1), 2, BAR)
        self.assertEqual(hook.occurrences, (0,))

    def test_without_a_repeat_the_densest_bar_stands_in(self):
        hook = find_hook(bar_of(OTHER, 0) + bar_of(HOOK, 1), 2, BAR)
        self.assertEqual((hook.bar, hook.occurrences), (1, (1,)))

    def test_a_played_repeat_need_not_be_exact(self):
        """Nobody lands twice on the same millisecond, or lets go on it."""
        loose = [fb.Note(pitch=note.pitch, start=note.start, dur=note.dur * 0.9)
                 for note in bar_of(HOOK, 1, late=0.03)]
        self.assertEqual(find_hook(bar_of(HOOK, 0) + loose, 2, BAR).occurrences, (0, 1))

    def test_a_downbeat_played_early_belongs_to_the_bar_it_opens(self):
        line = bar_of(HOOK, 0) + bar_of(HOOK, 1, late=-0.03)
        hook = find_hook(line, 2, BAR)
        self.assertEqual(hook.occurrences, (0, 1))
        self.assertEqual(len(hook.notes), len(HOOK))

    def test_an_odd_metre_is_cut_where_its_bars_are(self):
        figure = ((0.0, 0.5, 0), (1.5, 0.5, 2), (3.0, 0.5, 4))
        line = [note for bar in range(3) for note in bar_of(figure, bar, bar_len=3.5)]
        self.assertEqual(find_hook(line, 3, 3.5).occurrences, (0, 1, 2))

    def test_order_of_the_notes_does_not_matter(self):
        line = bar_of(HOOK, 0) + bar_of(OTHER, 1) + bar_of(HOOK, 2)
        self.assertEqual(find_hook(line, 3, BAR), find_hook(line[::-1], 3, BAR))

    def test_nothing_to_find_is_none(self):
        line = bar_of(HOOK, 0)
        singles = [fb.Note(pitch=60, start=bar * BAR, dur=1.0) for bar in range(4)]
        for name, args in {"empty line": ([], 4, BAR), "no bars": (line, 0, BAR),
                           "negative bars": (line, -1, BAR),
                           "no bar length": (line, 1, 0.0),
                           "one note a bar": (singles, 4, BAR),
                           "all past the end": (bar_of(HOOK, 6), 4, BAR)}.items():
            with self.subTest(name):
                self.assertIsNone(find_hook(*args))


class RhythmFit(unittest.TestCase):
    def assert_playable(self, fitted, gap):
        """On the sixteenth grid, one note at a time, inside the gap."""
        for start, dur in fitted:
            self.assertEqual((start * 4) % 1, 0)
            self.assertEqual((dur * 4) % 1, 0)
            self.assertGreaterEqual(dur, 0.25)
            self.assertLessEqual(start + dur, gap + 1e-6)
        for (start, dur), (after, _dur) in pairwise(fitted):
            self.assertLessEqual(start + dur, after)

    def test_a_gap_with_room_keeps_the_rhythm(self):
        hook = hook_of((0.0, 0.5), (0.5, 0.5), (1.0, 1.0))
        self.assertEqual(rhythm_fit(hook, 4.0), [(0.0, 0.5), (0.5, 0.5), (1.0, 1.0)])

    def test_a_shorter_gap_squeezes_it(self):
        hook = hook_of((0.0, 1.0), (1.0, 1.0), (2.0, 2.0))
        self.assertEqual(rhythm_fit(hook, 2.0), [(0.0, 0.5), (0.5, 0.5), (1.0, 1.0)])

    def test_the_quote_starts_with_the_gap_not_with_the_hooks_rest(self):
        hook = hook_of((2.0, 1.0), (3.0, 1.0))
        self.assertEqual(rhythm_fit(hook, 2.0), [(0.0, 1.0), (1.0, 1.0)])

    def test_every_bench_hook_fits_any_gap_or_says_no(self):
        for line in LINES:
            hook = find_hook(list(line.notes), line.bars, line.bar_len)
            if hook is None:
                continue
            for gap in (0.3, 0.5, 0.75, 1.0, 1.1, 1.5, 2.0, 3.5, 4.0):
                with self.subTest(line=line.name, gap=gap):
                    fitted = rhythm_fit(hook, gap)
                    self.assertNotEqual(len(fitted), 1)
                    self.assert_playable(fitted, gap)

    def test_a_chord_is_one_stroke(self):
        hook = hook_of((0.0, 0.5), (0.0, 1.0), (1.0, 1.0))
        self.assertEqual(rhythm_fit(hook, 2.0), [(0.0, 1.0), (1.0, 1.0)])

    def test_no_room_is_no_quote(self):
        hook = hook_of((0.0, 0.5), (0.5, 0.5))
        for gap in (0.0, -1.0, 0.25, 0.4):
            with self.subTest(gap=gap):
                self.assertEqual(rhythm_fit(hook, gap), [])
        self.assertEqual(rhythm_fit(hook_of(), 4.0), [])
        self.assertEqual(rhythm_fit(hook_of((0.0, 1.0)), 4.0), [])


if __name__ == "__main__":
    unittest.main()
