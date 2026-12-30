"""Every arrangement decision has a reason, and the reason is the rule that ran.

A plan that says what it did without saying why is a plan you cannot check. The
tests here hold the reasons to the arrangement: one per bar of chords, one per
section, the key, the styles, and the notes that had to be moved out of another
part's way. They also hold the reason to the score, so a chord can never win on
one number and explain itself with another.
"""
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, cli, decisions, harmony, render
from humppa.space import Space


def _args():
    import argparse
    return argparse.Namespace(tempo=96.0, key=None, llm="off", seed=7,
                              endpoint=None, model=None, temperature=0.0,
                              timeout=1.0, max_calls=0)


def _plan():
    plan, _, _, _ = cli.arrange(cli.demo_line(), _args())
    return plan


class DecisionTest(unittest.TestCase):
    def test_a_decision_reads_as_a_sentence(self):
        d = decisions.Decision(kind="chord", where="bar 7", choice="Am",
                               why="it holds the bar's melody")
        self.assertEqual(d.render(),
                         "bar 7: Am because it holds the bar's melody")

    def test_a_note_is_prose_and_not_a_decision(self):
        plan = _plan()
        note = next(d for d in plan.decisions if d.kind == "note")
        self.assertEqual(note.render(), note.choice)
        self.assertNotIn(note, plan.whys())


class PlanReasonTest(unittest.TestCase):
    def setUp(self):
        self.plan = _plan()

    def kinds(self, kind):
        return [d for d in self.plan.decisions if d.kind == kind]

    def test_the_key_says_how_sure_it_is(self):
        key = self.kinds("key")
        self.assertEqual(len(key), 1)
        self.assertIn("confidence", key[0].why)

    def test_every_section_says_its_length_and_its_level(self):
        sections = self.kinds("section")
        self.assertEqual(len(sections), len(self.plan.sections))
        for decision, section in zip(sections, self.plan.sections, strict=False):
            self.assertIn(f"{section.bars} bars", decision.choice)
            self.assertIn(f"{section.energy:.2f}", decision.choice)
            self.assertTrue(decision.why, "a section with no reason")

    def test_every_section_says_who_drives(self):
        drivers = self.kinds("driver")
        self.assertEqual(len(drivers), len(self.plan.sections))
        for decision in drivers:
            self.assertIn("drive", decision.choice)
            self.assertTrue(decision.why)

    def test_every_bar_has_its_chord_and_a_reason(self):
        # a busy bar can also carry a second chord, which is its own row and
        # says so in its where: this is the row for the bar itself
        chords = [d for d in self.kinds("chord")
                  if d.where.startswith("bar ") and "second half" not in d.where]
        self.assertEqual(len(chords), self.plan.bars)
        for bar, decision in enumerate(chords):
            self.assertEqual(decision.where, f"bar {bar + 1}")
            self.assertEqual(decision.choice, self.plan.chords[bar].name())
            self.assertTrue(decision.why, f"bar {bar + 1} has no reason")
            self.assertEqual(decision.source, "rules")

    def test_every_part_has_its_style_and_the_style_says_what_it_is(self):
        styles = self.kinds("style")
        self.assertEqual(len(styles), 4, [d.where for d in styles])
        for decision in styles:
            self.assertTrue(decision.why)

    def test_a_chord_that_holds_fewer_notes_says_what_decided_it(self):
        """Holding the most melody notes is the first rule, not the only one."""
        chords = self.kinds("chord")
        explained = [d for d in chords if "holds" in d.why]
        self.assertTrue(explained, "no chord reason mentions the melody")
        for decision in chords:
            if "holds" in decision.why and " but " in decision.why:
                return
        self.fail("no chord that won on something other than the note count "
                  "says so; the reasons are counts and nothing else")


class WeightClaimTest(unittest.TestCase):
    def reason(self, name, root, tones, notes, hits, held, motion="", bonus=False):
        return harmony.ChordReason(total=0.0, name=name, root=root, tones=tones,
                                   notes=notes, hits=hits, outside=0.0,
                                   flat_nine=0.0, longest_in=True, motion=motion,
                                   motion_bonus=bonus, held=held)

    def test_the_weight_claim_is_only_made_when_the_weight_is_higher(self):
        """A reason that says "more weight" has to be right about the weight."""
        chosen = self.reason("Am", 9, 3, 5, 3, held=4.0)
        heavier = self.reason("F", 5, 3, 5, 4, held=5.0)
        lighter = self.reason("F", 5, 3, 5, 4, held=3.0)
        self.assertNotIn("weight", chosen.describe(heavier),
                         "it claimed weight it does not have")
        claim = chosen.describe(lighter)
        self.assertIn("weight", claim)
        self.assertIn("4.0", claim)
        self.assertIn("3.0", claim)

    def test_the_demo_never_claims_weight_it_does_not_have(self):
        plan = _plan()
        for decision in [d for d in plan.decisions if d.kind == "chord"]:
            if "weight" not in decision.why:
                continue
            numbers = [float(part) for part in
                       decision.why.split("(")[1].split(")")[0].replace("against", " ")
                       .split()]
            self.assertGreater(numbers[0], numbers[1], decision.why)


class BandPathReasonTest(unittest.TestCase):
    def test_the_band_path_records_its_decisions_too(self):
        """The device arranges through make_plan; it has to explain itself too."""
        from humppa import arrange
        from humppa import fretboard as fb
        line = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
                for n in cli.demo_line().tracks[0].notes]
        plan = arrange.make_plan(line, 96.0, 4.0, 16)
        kinds = {d.kind for d in plan.decisions}
        for kind in ("key", "section", "chord"):
            self.assertIn(kind, kinds, f"{kind} is not recorded on the band path")
        chords = [d for d in plan.decisions
                  if d.kind == "chord" and "second half" not in d.where]
        self.assertEqual(len(chords), plan.bars)
        for decision in chords:
            self.assertTrue(decision.why)


class TieTest(unittest.TestCase):
    def test_a_tie_with_the_chords_own_extension_says_why_it_won(self):
        """Am and Am7 hold the same melody; the reason has to say what decided it."""
        plan = _plan()
        chords = [d for d in plan.decisions if d.kind == "chord"]
        explained = [d for d in chords if "never plays" in d.why or "tie" in d.why]
        self.assertTrue(explained,
                        "no chord that tied with its own extension says why it won")

    def test_a_bar_that_does_not_use_the_seventh_is_not_handed_one(self):
        plan = _plan()
        for bar, decision in enumerate([d for d in plan.decisions
                                        if d.kind == "chord"
                                        and "second half" not in d.where]):
            self.assertNotIn("7", decision.choice,
                             f"bar {bar + 1} was given an extension")


class ReasonAgreesWithScoreTest(unittest.TestCase):
    def test_the_reason_and_the_score_are_the_same_calculation(self):
        rng = random.Random(3)
        line = cli.demo_line().tracks[0].notes
        for _ in range(200):
            bar_start = rng.choice([0.0, 4.0, 8.0, 12.0])
            inside = [n for n in line
                      if bar_start <= n.start < bar_start + 4.0]
            if not inside:
                continue
            for chord in harmony.chord_pool(9, "minor")[:6]:
                previous = harmony.Chord(rng.randrange(12), "m")
                score = harmony.score_chord(chord, line, bar_start, 4.0, previous)
                reason = harmony.explain_chord(chord, line, bar_start, 4.0, previous)
                self.assertAlmostEqual(score, reason.total, places=9)
                self.assertEqual(reason.name, chord.name())

    def test_the_winner_explains_itself_against_the_runner_up(self):
        plan = _plan()
        chords = [d for d in plan.decisions if d.kind == "chord"]
        for decision in chords:
            self.assertNotIn("as does", decision.why.replace(" as does ", " "),
                             "a chord compares itself with its own quality")


class SpaceReasonTest(unittest.TestCase):
    def test_a_note_moved_out_of_the_way_is_one_decision_with_a_count(self):
        from humppa import fretboard as fb
        from humppa.instruments import INSTRUMENTS
        space = Space()
        space.add("keys", [fb.Note(pitch=64, start=0.0, dur=2.0)])
        notes = [fb.Note(pitch=64, start=0.0, dur=1.0),      # the same pitch
                 fb.Note(pitch=72, start=0.0, dur=1.0)]      # clear of it
        plan = type("P", (), {"decisions": []})()
        plan.decide = lambda *a, **k: plan.decisions.append(a)
        out = arrange._avoid(notes, space, INSTRUMENTS["piano"],
                             band=(55, 84), plan=plan, part="piano")
        self.assertEqual(len(out), 2)
        self.assertIn(72, [n.pitch for n in out], "the clear note stayed")
        self.assertIn(76, [n.pitch for n in out], "the clash moved an octave up")
        self.assertNotIn(64, [n.pitch for n in out], "the clash was left where it was")
        self.assertEqual(len(plan.decisions), 1, "one row, not one per note")
        kind, where, choice, why = plan.decisions[0]
        self.assertEqual(kind, "space")
        self.assertEqual(where, "the piano")
        self.assertIn("1 note(s) moved", choice)
        self.assertIn("already sounding", why)

    def test_mixed_moved_and_dropped_notes_say_both(self):
        from humppa import fretboard as fb
        from humppa.instruments import INSTRUMENTS
        space = Space()
        space.add("keys", [fb.Note(pitch=64, start=0.0, dur=2.0),
                           fb.Note(pitch=52, start=0.0, dur=2.0),
                           fb.Note(pitch=76, start=0.0, dur=2.0),
                           fb.Note(pitch=60, start=0.0, dur=2.0)])
        notes = [fb.Note(pitch=64, start=0.0, dur=1.0),
                 fb.Note(pitch=60, start=0.0, dur=1.0)]
        plan = type("P", (), {"decisions": []})()
        plan.decide = lambda *a, **k: plan.decisions.append(a)
        arrange._avoid(notes, space, INSTRUMENTS["piano"],
                       band=(48, 84), plan=plan, part="piano")
        _, _, choice, why = plan.decisions[0]
        self.assertIn("1 note(s) moved", choice)
        self.assertIn("1 dropped", choice)
        self.assertIn("dropped", why)

    def test_allow_move_false_does_not_claim_octaves_were_tried(self):
        from humppa import fretboard as fb
        from humppa.instruments import INSTRUMENTS
        space = Space()
        space.add("keys", [fb.Note(pitch=64, start=0.0, dur=2.0)])
        notes = [fb.Note(pitch=64, start=0.0, dur=1.0)]
        plan = type("P", (), {"decisions": []})()
        plan.decide = lambda *a, **k: plan.decisions.append(a)
        arrange._avoid(notes, space, INSTRUMENTS["piano"],
                       allow_move=False, band=(48, 84), plan=plan, part="piano")
        _, _, _, why = plan.decisions[0]
        self.assertIn("disabled", why)
        self.assertNotIn("neither octave", why)

    def test_same_root_runner_up_with_different_hits_is_explained(self):
        winner = harmony.ChordReason(total=2.0, name="Eb", root=3, tones=3,
                                     notes=3, hits=2, held=1.5, outside=0.5,
                                     flat_nine=0.0, longest_in=True,
                                     motion="", motion_bonus=False)
        runner = harmony.ChordReason(total=1.0, name="Ebm", root=3, tones=3,
                                     notes=3, hits=1, held=1.0, outside=1.0,
                                     flat_nine=0.0, longest_in=False,
                                     motion="", motion_bonus=False)
        text = winner.describe(runner)
        self.assertIn("Ebm holds 1", text)


class PlanSheetTest(unittest.TestCase):
    def test_the_sheet_prints_a_reason_for_every_bar(self):
        plan, _bundle, _parts, _line = cli.arrange(cli.demo_line(), _args())
        path = os.path.join(tempfile.mkdtemp(), "plan.md")
        render.plan_sheet(plan, path, {"bass": []}, [], "rules only", "your line")
        with open(path) as handle:
            text = handle.read()
        self.assertIn("## Why", text)
        self.assertIn("| where | what | why | decided by |", text)
        for bar in range(plan.bars):
            self.assertIn(f"| bar {bar + 1} |", text)
        # the second half of a busy bar gets its own row, and it is not the bar's
        rows = [row for row in text.split("\n")
                if row.startswith("| bar ") and not row.startswith("| bar |")
                and "second half" not in row]
        self.assertEqual(len(rows), plan.bars)
        for row in rows:
            cells = [c.strip() for c in row.strip("|").split("|")]
            self.assertTrue(cells[2], f"a bar row with no reason: {row}")
            self.assertEqual(cells[3], "rules")


if __name__ == "__main__":
    unittest.main()
