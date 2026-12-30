"""The drums are written against the bass, not against the bar grid."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import drummap, parts, pocket
from humppa.fretboard import Note
from humppa.harmony import Chord
from humppa.plan import Plan, build_sections
from humppa.styles import style_for

BARS = 4
BAR_LEN = 4.0
BPM = 96.0
KICK = drummap.GM.note_for("kick")


def bass_note(beat, pitch=45):
    return Note(pitch=pitch, start=beat, dur=0.4, velocity=96)


def plan_for(energy=0.9):
    sections = build_sections(BARS)
    for section in sections:
        section.energy = energy
    return Plan(bpm=BPM, bar_len=BAR_LEN, bars=BARS, tonic=9, mode="minor",
                sections=sections, chords=[Chord(9, "m")] * BARS)


def drum_part(bass, style="rock", energy=0.9):
    plan = plan_for(energy)
    part = parts.drums_part(plan, style_for("drum-kit", style), drummap.GM, bass=bass)
    return plan, part


def kicks(part):
    return sorted(round(n.start, 4) for n in part.notes if n.pitch == KICK)


class Groove(unittest.TestCase):
    def test_the_kick_lands_on_a_bass_note_the_grid_does_not_have(self):
        # rock kicks on one and three; the bass plays on four, and the kick
        # follows the bass rather than the pattern
        _plan, part = drum_part([bass_note(0.0), bass_note(3.0)])
        self.assertIn(3.0, kicks(part))

    def test_the_kick_is_not_doubled_where_the_bass_already_has_one(self):
        _plan, part = drum_part([bass_note(0.0), bass_note(2.0)])
        self.assertEqual(kicks(part).count(0.0), 1)
        self.assertEqual(len(kicks(part)), len(set(kicks(part))))

    def test_a_syncopated_answer_goes_where_the_bass_leaves_a_gap(self):
        # the bass is silent on the and of two, so that is where the drums can
        # answer; on the and of three the bass plays, so they do not
        # a loud bar now plays the busy pattern, which already has a kick on the
        # and of two, so the answer takes the next gap the bass leaves rather
        # than doubling a kick the pattern already has
        _plan, part = drum_part([bass_note(0.0), bass_note(3.5)])
        self.assertIn(2.5, kicks(part))
        self.assertEqual(kicks(part).count(1.5), 1)

    def test_a_quiet_section_gets_no_answers(self):
        _plan, part = drum_part([bass_note(0.0), bass_note(3.5)], energy=0.4)
        self.assertNotIn(1.5, kicks(part))

    def test_the_part_says_which_rule_put_a_kick_there(self):
        plan, _part = drum_part([bass_note(0.0), bass_note(3.0)])
        groove = [d for d in plan.decisions if d.kind == "groove"]
        self.assertTrue(groove)
        self.assertTrue(any("bass" in d.why for d in groove), [d.why for d in groove])


class Pocket(unittest.TestCase):
    def test_a_kick_on_the_bass_scores_higher_than_one_between_it(self):
        on = pocket.score([0.0, 2.0], [0.0, 2.0])
        between = pocket.score([1.0, 3.0], [0.0, 2.0])
        self.assertGreater(on, between)
        self.assertEqual(on, 1.0)

    def test_a_kick_a_hair_off_the_bass_is_penalised(self):
        flam = pocket.score([0.02], [0.0])
        self.assertLess(flam, pocket.score([0.0], [0.0]))
        self.assertEqual(flam, 0.0)

    def test_no_kicks_is_not_a_perfect_score(self):
        self.assertEqual(pocket.score([], [0.0, 2.0]), 0.0)

    def test_a_part_with_no_bass_at_all_scores_nothing(self):
        # a kick with no bass near it is an answer only when there is a bass to
        # answer; with no bass in the part there is no pocket to claim
        self.assertEqual(pocket.score([0.0, 2.0], []), 0.0)

    def test_the_score_has_words_for_the_plan_sheet(self):
        self.assertIn("pocket", pocket.words(0.9))
        self.assertIn("0.90", pocket.words(0.9))


if __name__ == "__main__":
    unittest.main()
