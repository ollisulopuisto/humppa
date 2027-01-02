"""Every take scored by its faults, the same way every time."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))

from lines import LINES

from humppa import band, rank, takes
from humppa.rank import Score

BALLAD = next(line for line in LINES if line.name == "slow-ballad")


def ranked(line=BALLAD, **options):
    return rank.rank_takes(list(line.notes), line.bpm, line.bar_len, line.bars,
                           metre=line.signature, **options)


def played(take, line=BALLAD, **options):
    return band.arrange_band(list(line.notes), line.bpm, line.bar_len, line.bars,
                             metre=line.signature, take=take, **options)


class Ranking(unittest.TestCase):
    def test_every_take_once_and_lowest_first(self):
        order = ranked()
        self.assertEqual(sorted(one.take for one in order), list(range(len(band.TAKES))))
        totals = [one.score.total for one in order]
        self.assertEqual(totals, sorted(totals))
        self.assertGreater(len(set(totals)), 1)

    def test_the_same_line_ranks_the_same_twice(self):
        self.assertEqual(ranked(), ranked())

    def test_feel_does_not_move_the_ranking(self):
        """The drift is how a part is played, not what is wrong with it."""
        self.assertEqual(ranked(), ranked(humanise=1.0, swing=0.6))

    def test_a_clash_outweighs_any_repetition(self):
        self.assertLess(Score(0, 0, 1.0).total, Score(2, 0, 0.0).total)
        self.assertLessEqual(Score(0, 0, 1.0).total, Score(0, 1, 0.0).total)

    def test_the_winner_has_no_more_faults_than_any_other(self):
        for line in LINES:
            with self.subTest(line.name):
                order = ranked(line)
                faults = [one.score.clashes + one.score.unplayable for one in order]
                self.assertEqual(faults[0], min(faults))

    def test_only_the_takes_asked_for(self):
        self.assertEqual([one.take for one in ranked(takes=[2])], [2])
        for wrong in ([], [-1], [len(band.TAKES)]):
            with self.subTest(wrong), self.assertRaises(ValueError):
                ranked(takes=wrong)


class Faults(unittest.TestCase):
    def test_a_section_is_checked_player_by_player(self):
        """Three string players are not one player with a 39 semitone hand."""
        strings = next(n for n, take in enumerate(band.TAKES) if take.name == "with strings")
        whole = played(strings, humanise=0)
        self.assertIsNotNone(whole.parts["strings"].problems)
        self.assertFalse([p for p in rank.problems(whole) if "string section" in p])

    def test_a_players_own_problem_is_counted(self):
        whole = played(0, humanise=0)
        before = rank.score(whole)
        whole.parts["strings"] = band.BandPart("strings", None, whole.parts["bass"].part,
                                               problems=["the viola cannot reach"])
        self.assertEqual(rank.score(whole).unplayable, before.unplayable + 1)

    def test_a_note_off_the_neck_is_counted(self):
        whole = played(0, humanise=0)
        before = rank.score(whole).unplayable
        bass = whole.parts["bass"].part
        bass.notes[0] = replace(bass.notes[0], pitch=5)
        self.assertGreater(rank.score(whole).unplayable, before)


class OnTheCommandLine(unittest.TestCase):
    def run_takes(self, *flags):
        with tempfile.TemporaryDirectory() as folder:
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                self.assertEqual(takes.main(["--demo", "--out-dir", folder, *flags]), 0)
            return sorted(os.listdir(folder)), said.getvalue()

    def test_the_scores_come_after_the_files(self):
        files, said = self.run_takes()
        self.assertEqual(len(files), len(band.TAKES))
        table = said.split("lowest score first")[1].splitlines()[1:]
        self.assertEqual(len(table), len(band.TAKES))

    def test_best_writes_the_first_in_the_table_and_nothing_else(self):
        files, said = self.run_takes("--best")
        first = said.split("lowest score first")[1].splitlines()[1]
        number, name = first.split("  ")[1].split(" ", 1)
        self.assertEqual(files, [f"{number} {name.strip()}.mid"])


if __name__ == "__main__":
    unittest.main()
