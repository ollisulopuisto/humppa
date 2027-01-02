"""Arrangement moves: the band stops, or leaves one player alone for a bar."""
import copy
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb
from humppa.moves import solo_role, stop_bar

BAR = 4.0


def note(start, dur=1.0, pitch=40, **fields):
    return fb.Note(pitch=pitch, start=start, dur=dur, **fields)


def band(bars=6):
    """Quarters in the bass, whole notes in the keys, eighths in the drums."""
    return {
        "bass": [note(beat) for beat in range(bars * 4)],
        "harmony": [note(bar * BAR, 4.0, 64) for bar in range(bars)],
        "drums": [note(step / 2, 0.25, 42) for step in range(bars * 8)],
    }


def sounding(notes, start, end):
    return [n for n in notes if n.start < end and n.end > start]


class StopBar(unittest.TestCase):
    def stop(self, parts, **changes):
        return stop_bar(parts, **{"bar": 3, "beat": 1.0, "bar_len": BAR, **changes})

    def test_nothing_sounds_from_the_stop_to_the_end_of_the_bar(self):
        for role, notes in self.stop(band()).items():
            with self.subTest(role):
                self.assertEqual(sounding(notes, 13.0, 16.0), [])

    def test_a_ringing_note_is_cut_at_the_stop(self):
        keys = self.stop(band())["harmony"]
        self.assertEqual([(n.start, n.end) for n in keys if n.start == 12.0], [(12.0, 13.0)])

    def test_a_note_held_from_an_earlier_bar_is_cut_too(self):
        out = self.stop({"harmony": [note(8.0, 12.0)]})
        self.assertEqual([(n.start, n.end) for n in out["harmony"]], [(8.0, 13.0)])

    def test_a_stop_on_the_downbeat_empties_the_bar(self):
        for notes in self.stop(band(), beat=0.0).values():
            self.assertEqual(sounding(notes, 12.0, 16.0), [])

    def test_the_bars_around_it_are_untouched(self):
        before = band()
        for role, notes in self.stop(before).items():
            for start, end in ((0.0, 12.0), (16.0, 24.0)):
                with self.subTest(role=role, start=start):
                    self.assertEqual([n for n in notes if start <= n.start < end],
                                     [n for n in before[role] if start <= n.start < end])

    def test_a_cut_note_keeps_everything_but_its_length(self):
        played = note(12.0, 4.0, 45, string=1, fret=5, finger=2, position=4,
                      role="bass", source="rule", velocity=101)
        cut = self.stop({"bass": [played]})["bass"][0]
        self.assertEqual(cut.dur, 1.0)
        self.assertEqual(replace(cut, dur=4.0), played)

    def test_a_cut_does_not_leave_a_click(self):
        """A note struck a hair before the stop is a mistake, not a short note."""
        self.assertEqual(self.stop({"bass": [note(12.99)]})["bass"], [])

    def test_an_odd_metre_stops_in_its_own_bar(self):
        out = self.stop({"bass": [note(beat / 2, 0.5) for beat in range(21)]},
                        bar=1, beat=1.5, bar_len=3.5)
        self.assertEqual(sounding(out["bass"], 5.0, 7.0), [])
        self.assertEqual(len(out["bass"]), 21 - 4)

    def test_out_of_range_is_refused(self):
        for changes in ({"bar": -1}, {"beat": -0.5}, {"beat": 4.0}, {"bar_len": 0.0}):
            with self.subTest(changes), self.assertRaises(ValueError):
                self.stop(band(), **changes)


class SoloRole(unittest.TestCase):
    def solo(self, parts, **changes):
        return solo_role(parts, **{"role": "bass", "bar": 4, "bar_len": BAR, **changes})

    def test_only_the_soloist_sounds_in_the_bar(self):
        before = band()
        before["harmony"].append(note(14.0, 4.0, 67))      # rings into the solo
        out = self.solo(before)
        self.assertEqual(out["bass"], before["bass"])
        for role in ("harmony", "drums"):
            with self.subTest(role):
                self.assertEqual(sounding(out[role], 16.0, 20.0), [])

    def test_the_bars_around_it_are_untouched(self):
        before = band()
        out = self.solo(before)
        for role, notes in before.items():
            with self.subTest(role):
                self.assertEqual([n for n in out[role] if not 16.0 <= n.start < 20.0],
                                 [n for n in notes if not 16.0 <= n.start < 20.0])

    def test_an_unknown_role_is_refused(self):
        with self.assertRaises(KeyError):
            self.solo(band(), role="tuba")

    def test_out_of_range_is_refused(self):
        for changes in ({"bar": -1}, {"bar_len": 0.0}):
            with self.subTest(changes), self.assertRaises(ValueError):
                self.solo(band(), **changes)


class BothMoves(unittest.TestCase):
    MOVES = (lambda parts: stop_bar(parts, bar=3, beat=1.0, bar_len=BAR),
             lambda parts: solo_role(parts, role="bass", bar=3, bar_len=BAR))

    def test_what_the_user_played_is_never_cut(self):
        for move in self.MOVES:
            for role in ("line", "existing"):
                with self.subTest(role):
                    before = {**band(), role: [note(12.0, 4.0, 72), note(14.0, 1.0, 74)]}
                    self.assertEqual(move(before)[role], before[role])

    def test_the_parts_passed_in_are_not_changed(self):
        for move in self.MOVES:
            before = band()
            kept = copy.deepcopy(before)
            move(before)
            self.assertEqual(before, kept)

    def test_a_bar_past_the_end_changes_nothing(self):
        before = band()
        self.assertEqual(stop_bar(before, bar=40, beat=1.0, bar_len=BAR), before)
        self.assertEqual(solo_role(before, role="bass", bar=40, bar_len=BAR), before)


if __name__ == "__main__":
    unittest.main()
