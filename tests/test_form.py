"""The form: phrases read from the line, and what each section means.

The old sections were four-bar blocks with an energy number, which is a grid
rather than a form: every block looked the same to the band, so the fill went on
the last bar of the piece as happily as on the bar before the chorus. These
tests hold the form to the line it was read from, and the states to what the
band then does with them.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, form
from humppa.fretboard import Note
from humppa.plan import build_sections

BAR = 4.0


def line_from(bars, pattern=None):
    """One note per beat, or a per-bar count from `pattern`."""
    notes = []
    for bar in range(bars):
        count = 4 if pattern is None else pattern[bar % len(pattern)]
        for beat in range(count):
            notes.append(Note(pitch=60 + (bar % 4), start=bar * BAR + beat, dur=0.5,
                              velocity=96))
    return notes


class PhraseTest(unittest.TestCase):
    def test_a_bar_that_repeats_its_neighbour_has_no_novelty(self):
        line = line_from(8)
        vectors = form.bar_vectors(line, 8, BAR)
        values = form.novelty(vectors)
        self.assertTrue(all(v < 1e-9 for v in values), values)

    def test_a_bar_that_departs_stands_out(self):
        line = line_from(8, pattern=[4, 4, 4, 1])
        values = form.novelty(form.bar_vectors(line, 8, BAR))
        peak = max(range(len(values)), key=lambda i: values[i])
        self.assertIn(peak, (3, 4), values)

    def test_phrases_tile_the_arrangement(self):
        line = line_from(16)
        found = form.phrases(line, 16, BAR)
        self.assertEqual(found[0].start_bar, 0)
        self.assertEqual(found[-1].end_bar, 16)
        for earlier, later in zip(found, found[1:], strict=False):
            self.assertEqual(earlier.end_bar, later.start_bar)
        for part in found:
            self.assertGreaterEqual(part.bars, 2, "a one-bar phrase is a stutter")

    def test_a_repeating_phrase_keeps_its_letter(self):
        line = line_from(16, pattern=[4, 2, 4, 1])
        found = form.phrases(line, 16, BAR)
        labels = [p.label for p in found]
        self.assertEqual(labels[0], labels[2], labels)
        self.assertEqual(labels[1], labels[3], labels)


class StateTest(unittest.TestCase):
    def test_the_last_phrase_is_the_ending_and_does_not_fill(self):
        states = form.build_form(line_from(16), 16, BAR)
        self.assertEqual(states[-1].state, "ending")
        self.assertFalse(states[-1].fill)
        for state in states[:-1]:
            self.assertTrue(state.fill, f"{state.label} has no fill")
            self.assertNotEqual(state.state, "ending")

    def test_a_bar_the_line_stops_in_is_a_break(self):
        line = [n for n in line_from(16) if not 24.0 <= n.start < 25.5]
        states = form.build_form(line, 16, BAR)
        breaks = [s for s in states if s.state == "break"]
        self.assertTrue(breaks, [(s.state, s.start_bar, s.bars) for s in states])
        self.assertEqual(breaks[0].start_bar, 6)
        self.assertEqual(breaks[0].bars, 1)

    def test_a_held_note_is_not_a_break(self):
        """A phrase that ends on one long note has stopped playing, not stopped."""
        line = [n for n in line_from(16) if not 60.0 <= n.start < 64.0]
        line.append(Note(pitch=48, start=60.0, dur=4.0, velocity=90))
        states = form.build_form(line, 16, BAR)
        self.assertNotIn("break", [s.state for s in states])

    def test_a_sparse_opening_is_an_intro(self):
        sparse = [Note(pitch=60, start=bar * BAR, dur=0.5, velocity=80)
                  for bar in range(4)]
        dense = [Note(pitch=62, start=bar * BAR + beat, dur=0.5, velocity=96)
                 for bar in range(4, 16) for beat in range(4)]
        states = form.build_form(sparse + dense, 16, BAR)
        self.assertEqual(states[0].state, "intro", [(s.state, s.start_bar) for s in states])

    def test_every_state_carries_a_reason(self):
        for state in form.build_form(line_from(16), 16, BAR):
            self.assertTrue(state.why)

    def test_the_states_cover_every_bar_once(self):
        states = form.build_form(cli.demo_line().tracks[0].notes, 16, BAR)
        covered = []
        for state in states:
            covered.extend(range(state.start_bar, state.end_bar))
        self.assertEqual(covered, list(range(16)))


class EdgeCaseTest(unittest.TestCase):
    def test_a_silent_bar_at_the_start_of_a_phrase_is_a_break_not_an_empty_section(self):
        """A section of zero bars is not a state, it is a bug with a label."""
        line = [Note(pitch=60, start=bar * BAR + beat, dur=0.5, velocity=96)
                for bar in range(16) for beat in range(4) if bar != 4]
        states = form.build_form(line, 16, BAR)
        for state in states:
            self.assertGreater(state.bars, 0, [(s.state, s.start_bar, s.bars)
                                               for s in states])
        self.assertIn("break", [s.state for s in states],
                      [(s.state, s.start_bar, s.bars) for s in states])
        covered = [bar for state in states
                   for bar in range(state.start_bar, state.end_bar)]
        self.assertEqual(covered, list(range(16)))

    def test_labels_keep_going_past_z(self):
        self.assertEqual(form.label_for(0), "A")
        self.assertEqual(form.label_for(25), "Z")
        self.assertEqual(form.label_for(26), "A2")
        self.assertEqual(form.label_for(27), "B2")

    def test_more_than_four_different_phrases_get_their_own_letters(self):
        """Six different phrases are six phrases, not four and two more Ds."""
        beats = [(0,), (0, 1), (0, 1, 2), (0, 1, 2, 3),
                 (0.5, 1.5, 2.5, 3.5), (0, 2)]
        line = []
        for phrase, offsets in enumerate(beats):
            for bar in range(4):
                for beat in offsets:
                    line.append(Note(pitch=60 + phrase,
                                     start=(phrase * 4 + bar) * BAR + beat,
                                     dur=0.5, velocity=80 + 5 * phrase))
        found = form.phrases(line, 24, BAR)
        labels = [p.label for p in found]
        self.assertEqual(len(set(labels)), len(found), labels)

    def test_a_break_at_phrase_end_keeps_the_fill_before_it(self):
        line = [Note(pitch=60, start=bar * BAR + beat, dur=0.5, velocity=96)
                for bar in range(16) for beat in range(4) if bar != 7]
        states = form.build_form(line, 16, BAR)
        brk = next(s for s in states if s.state == "break")
        before = next(s for s in states if s.end_bar == brk.start_bar)
        self.assertTrue(before.fill, states)
        for state in states:
            if not state.fill:
                self.assertNotIn("transition into the next phrase", state.why)


class GridFallbackTest(unittest.TestCase):
    def test_without_a_line_the_grid_still_stands(self):
        sections = build_sections(16)
        self.assertEqual([s.start_bar for s in sections], [0, 4, 8, 12])
        self.assertTrue(all(s.fill for s in sections[:-1]))
        self.assertFalse(sections[-1].fill)
        self.assertEqual(sections[-1].state, "ending")

    def test_with_a_line_the_sections_come_from_the_form(self):
        line = cli.demo_line().tracks[0].notes
        sections = build_sections(16, line, BAR)
        states = form.build_form(line, 16, BAR)
        self.assertEqual([s.state for s in sections], [s.state for s in states])
        self.assertEqual([s.fill for s in sections], [s.fill for s in states])


if __name__ == "__main__":
    unittest.main()
