import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import fretboard as fb, instruments, physics
from humppa.fretboard import Note

BPM = 96.0


def notes(spec):
    return [Note(pitch=p, start=s, dur=d, velocity=v) for p, s, d, v in spec]


class Physics(unittest.TestCase):
    def each(self):
        for slug in instruments.ORDER:
            yield instruments.INSTRUMENTS[slug]

    def test_every_instrument_reports_its_own_range(self):
        for instrument in self.each():
            too_low = notes([(instrument.lo - 5, 0.0, 1.0, 90)])
            too_high = notes([(instrument.hi + 5, 0.0, 1.0, 90)])
            self.assertTrue(physics.check(too_low, instrument, BPM), instrument.name)
            self.assertTrue(physics.check(too_high, instrument, BPM), instrument.name)

    def test_piano_cannot_stretch_further_than_a_tenth(self):
        piano = instruments.INSTRUMENTS["piano"]
        wide = notes([(36, 0.0, 1.0, 90), (84, 0.0, 1.0, 90)])
        self.assertTrue(physics.check(wide, piano, BPM))
        fixed = physics.apply(wide, piano, BPM)
        self.assertLessEqual(max(n.pitch for n in fixed) - min(n.pitch for n in fixed),
                             piano.span)
        self.assertEqual(physics.check(fixed, piano, BPM), [])

    def test_drum_kit_has_four_limbs(self):
        kit = instruments.INSTRUMENTS["drum-kit"]
        five = notes([(36, 0.0, 0.25, 100), (38, 0.0, 0.25, 100),
                      (42, 0.0, 0.25, 100), (49, 0.0, 0.25, 100),
                      (45, 0.0, 0.25, 100)])
        self.assertTrue(physics.check(five, kit, BPM))
        self.assertLessEqual(len(physics.apply(five, kit, BPM)), 4)

    def test_percussion_is_two_hands(self):
        perc = instruments.INSTRUMENTS["percussion"]
        three = notes([(70, 0.0, 0.2, 80), (54, 0.0, 0.2, 80), (82, 0.0, 0.2, 80)])
        self.assertTrue(physics.check(three, perc, BPM))
        self.assertLessEqual(len(physics.apply(three, perc, BPM)), 2)

    def test_strings_need_a_bow_change(self):
        strings = instruments.INSTRUMENTS["strings"]
        back_to_back = notes([(60, 0.0, 2.0, 80), (60, 2.0, 2.0, 80)])
        self.assertTrue(physics.check(back_to_back, strings, BPM))
        self.assertEqual(physics.check(physics.apply(back_to_back, strings, BPM),
                                       strings, BPM), [])

    def test_brass_needs_breath(self):
        brass = instruments.INSTRUMENTS["brass"]
        run_on = notes([(60, 0.0, 1.0, 90), (62, 0.6, 1.0, 90)])
        self.assertTrue(physics.check(run_on, brass, BPM))

    def test_bass_may_sound_two_strings_but_not_three(self):
        bass = instruments.INSTRUMENTS["electric-bass"]
        self.assertEqual(physics.check(notes([(33, 0.0, 1.0, 90), (40, 0.5, 1.0, 90)]),
                                       bass, BPM), [])
        three = notes([(33, 0.0, 1.0, 90), (40, 0.5, 1.0, 90), (45, 0.5, 1.0, 90)])
        self.assertTrue(physics.check(three, bass, BPM))

    def test_organ_has_no_dynamics(self):
        organ = instruments.INSTRUMENTS["organ"]
        out = physics.apply(notes([(60, 0.0, 1.0, 40), (64, 1.0, 1.0, 127)]), organ, BPM)
        self.assertEqual({n.velocity for n in out}, {90})

    def test_every_instrument_and_style_combination_is_clean(self):
        from humppa import arrange, cli, styles
        line = [Note(pitch=n.pitch, start=n.start, dur=n.dur)
                for n in cli.demo_line().tracks[0].notes]
        for instrument in self.each():
            for style in styles.styles_for(instrument.slug):
                plan, part, problems, findings, _ = arrange.arrange_for_role(
                    line, BPM, 4.0, 16, instrument.role, instrument, style=style.slug)
                self.assertEqual(problems, [], f"{instrument.name}/{style.slug}")
                self.assertEqual(findings, [], f"{instrument.name}/{style.slug}")
                self.assertGreater(len(part.notes), 0, f"{instrument.name}/{style.slug}")

    def test_every_instrument_passes_its_own_part(self):
        from humppa import arrange, cli
        line = [Note(pitch=n.pitch, start=n.start, dur=n.dur)
                for n in cli.demo_line().tracks[0].notes]
        for instrument in self.each():
            plan, part, problems, findings, _ = arrange.arrange_for_role(
                line, BPM, 4.0, 16, instrument.role, instrument)
            self.assertEqual(problems, [], instrument.name)
            self.assertEqual(findings, [], instrument.name)
            self.assertGreater(len(part.notes), 0, instrument.name)


if __name__ == "__main__":
    unittest.main()
