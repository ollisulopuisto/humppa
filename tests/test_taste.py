"""Choices a listener notices: no chord against the tune, drums that breathe, a top voice."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, cli, drummap, parts, styles
from humppa import fretboard as fb
from humppa.instruments import INSTRUMENTS
from humppa.space import Space


def demo_plan():
    line = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in cli.demo_line().tracks[0].notes]
    return line, arrange.make_plan(line, 96.0, 4.0, 16)


class SecondChord(unittest.TestCase):
    def test_no_preparation_puts_a_tone_a_semitone_from_the_tune(self):
        """E7 has a G sharp in it, and the demo sings a G natural over that half bar."""
        line, plan = demo_plan()
        for bar, chord in enumerate(plan.halves):
            if chord is None:
                continue
            for note in line:
                if not bar * 4.0 + 2.0 <= note.start < bar * 4.0 + 4.0:
                    continue
                pc = note.pitch % 12
                rubs = [t for t in chord.pcs if (t - pc) % 12 in (1, 11)]
                self.assertFalse(pc not in chord.pcs and rubs,
                                 f"bar {bar + 1}: {chord.name()} under {fb.pitch_name(note.pitch)}")

    def test_a_sung_third_suspends_the_preparation_instead_of_losing_it(self):
        _, plan = demo_plan()
        self.assertEqual(plan.halves[7].name(), "Esus4")

    def test_a_preparation_the_tune_agrees_with_is_kept(self):
        """The rule is about rubs, not about having fewer chords."""
        line = [fb.Note(pitch=p, start=float(i), dur=1.0, velocity=112)
                for i, p in enumerate([72, 76, 74, 71, 72, 76, 79, 72] * 4)]
        plan = arrange.make_plan(line, 96.0, 4.0, 8, tonic=0, mode="major")
        plan.sections[0].energy = 0.9
        plan.chords[0], plan.chords[1] = arrange.Chord(9, "m"), arrange.Chord(0, "")
        arrange.add_second_chords(plan, line)
        self.assertEqual(plan.halves[0].name(), "G7")


class Drums(unittest.TestCase):
    def setUp(self):
        _, self.plan = demo_plan()
        self.notes = parts.drums_part(self.plan, styles.style_for("drum-kit", "rock"),
                                      drummap.GM).notes
        self.loud = next(b for b in range(16) if self.plan.section_of(b).energy >= 0.7)

    def bar(self, bar, role):
        pitch = drummap.GM.note_for(role)
        return {round(n.start - bar * 4.0, 3): n.velocity for n in self.notes
                if n.pitch == pitch and bar * 4.0 <= n.start < bar * 4.0 + 4.0}

    def test_the_hats_lean_on_the_beat(self):
        quiet, loud = self.bar(0, "hat"), self.bar(self.loud, "hat")
        self.assertGreater(quiet[0.0], quiet[0.5])
        self.assertGreater(loud[0.0], loud[0.5])
        self.assertGreater(loud[0.5], loud[0.25])

    def test_a_loud_bar_has_ghost_notes_far_under_the_backbeat(self):
        loud = self.bar(self.loud, "snare")
        ghosts = [v for beat, v in loud.items() if beat not in (1.0, 3.0)]
        self.assertTrue(ghosts)
        self.assertLess(max(ghosts), loud[1.0] / 2)
        self.assertEqual(set(self.bar(0, "snare")), {1.0, 3.0}, "a quiet bar stays bare")


class Keys(unittest.TestCase):
    def test_the_top_voice_of_a_chord_sings(self):
        line, plan = demo_plan()
        space = Space()
        space.add("line", line)
        piano = INSTRUMENTS["piano"]
        chords: dict[float, list[fb.Note]] = {}
        for note in parts.keys_part(plan, space, piano, styles.style_for("piano", "comp"),
                                    None).notes:
            chords.setdefault(note.start, []).append(note)
        stacked = [sorted(c, key=lambda n: n.pitch) for c in chords.values() if len(c) > 1]
        self.assertTrue(stacked)
        for chord in stacked:
            self.assertGreater(chord[-1].velocity, max(n.velocity for n in chord[:-1]))


if __name__ == "__main__":
    unittest.main()
