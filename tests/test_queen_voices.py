"""Queen's vocal harmony: a close block of voices moving under the line.

His ask was "Queen vocal harmony like in Queen". What Queen does is a stack of
three or four voices under the lead: the harmony sits below the singer, inside an
octave, no two voices on the same note, every voice a chord tone, and each one
moving as little as it can from where it was. This is that, offered as a style
the harmony part can be played in, so nothing that is arranged today moves.
"""
import importlib.util
import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import arrange, instruments, styles, voicing
from humppa.harmony import Chord

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_spec = importlib.util.spec_from_file_location(
    "make_device", os.path.join(ROOT, "device", "make_device.py"))
make_device = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_device)

LO, HI = 55, 79          # the strings' register, G3 to G5


class TheBlock(unittest.TestCase):
    def test_three_voices_inside_an_octave_on_chord_tones(self):
        chord = Chord(0, "")            # C E G
        voices = voicing.choir(None, chord, LO, HI, voices=3, lead=72)
        self.assertEqual(len(voices), 3)
        self.assertEqual(voices, sorted(set(voices)), "voices are in order and apart")
        self.assertTrue(all(pitch % 12 in chord.pcs for pitch in voices),
                        f"{voices} are not all C, E or G")
        self.assertLessEqual(voices[-1] - voices[0], 12, "the block fits an octave")
        gaps = [b - a for a, b in itertools.pairwise(voices)]
        self.assertTrue(all(gap >= 3 for gap in gaps),
                        f"{gaps}: two voices that close read as one")

    def test_the_harmony_sits_below_the_line(self):
        """The line is the lead singer, so the stack is under it, not on it."""
        chord = Chord(0, "")
        voices = voicing.choir(None, chord, LO, HI, voices=3, lead=72)
        self.assertLessEqual(voices[-1], 72 - 3, "the top voice doubles the line")
        self.assertGreaterEqual(voices[-1], 72 - 12, "the stack drifted too far down")

    def test_a_line_note_off_the_chord_takes_the_nearest_one_below(self):
        chord = Chord(0, "")            # C E G, and the line sings F#
        voices = voicing.choir(None, chord, LO, HI, voices=3, lead=66)
        # E is only a second under F#, so the stack sits on C: a third under the
        # line is the closest a separate voice can be without crowding it
        self.assertEqual(voices[-1], 60)
        self.assertLessEqual(voices[-1], 66 - 3)

    def test_a_low_line_is_never_sung_over(self):
        """A lead at the bottom of the range: the harmony stays under it, or silent.

        The strings go down to C3 and the brass to A2, so a low line leaves no
        room for a third voice under it. The block must shrink or fall silent
        rather than put a voice on the singer.
        """
        for lo, hi in ((48, 91), (45, 84)):
            for lead in (49, 52, 55, 60):
                voices = voicing.choir(None, Chord(0, ""), lo, hi, voices=3,
                                       lead=lead)
                self.assertTrue(all(lo <= pitch < lead for pitch in voices),
                                f"{lo}-{hi} with a lead of {lead}: {voices} "
                                f"reaches the singer")

    def test_the_voices_move_as_little_as_they_can(self):
        first = voicing.choir(None, Chord(0, ""), LO, HI, voices=3, lead=72)
        second = voicing.choir(first, Chord(5, ""), LO, HI, voices=3, lead=72)
        moved = voicing.motion(first, second)
        self.assertTrue(all(distance <= 5 for distance in moved),
                        f"{moved}: a voice jumped")

    def test_a_loud_section_takes_a_fourth_voice(self):
        four = voicing.choir(None, Chord(0, ""), LO, HI, voices=4, lead=76)
        self.assertEqual(len(four), 4)
        self.assertLessEqual(four[-1] - four[0], 12)


class TheStyle(unittest.TestCase):
    def test_the_harmony_part_can_be_played_this_way(self):
        for slug in ("strings", "brass"):
            style = styles.style_for(slug, "queen")
            self.assertEqual(style.slug, "queen", f"{slug} has no queen style")
            self.assertEqual(style.texture, "choir")

    def test_the_device_offers_it_and_in_the_same_order(self):
        """band.js sends the index of the menu item, so the two lists are one list."""
        with open(os.path.join(ROOT, "device", "band.js")) as handle:
            source = handle.read()
        listed = source.split("const STYLES = [", 1)[1].split("];", 1)[0]
        js = [item.strip().strip("'\"") for item in listed.replace("\n", " ").split(",")]
        js = [item for item in js if item]
        menu = None
        for box in make_device.patcher()["patcher"]["boxes"]:
            if box["box"]["id"] == "obj-style":
                menu = [item for item in box["box"]["items"] if item != ","]
        self.assertIsNotNone(menu)
        self.assertEqual(js, menu, "the device's style menu and band.js disagree")
        self.assertIn("queen", menu)


class ThePart(unittest.TestCase):
    """Through arrange_for_role, because that is the path the device takes."""

    def arrange(self, style_name, line_pitches=(72, 71, 69, 67), slug="strings"):
        line = [arrange.fb.Note(pitch=pitch, start=float(bar * 4), dur=4.0,
                                velocity=96)
                for bar, pitch in enumerate(line_pitches)]
        plan, part, _problems, _findings, _style = arrange.arrange_for_role(
            line, 96.0, 4.0, len(line_pitches), "harmony",
            instruments.INSTRUMENTS[slug], style=style_name)
        return plan, line, part

    def test_the_strings_sing_the_block_when_the_queen_style_is_chosen(self):
        """Strings normally go to the section writer; the choir style takes over."""
        plan, line, part = self.arrange("queen")
        for bar in range(plan.bars):
            start = bar * plan.bar_len
            voices = [note.pitch for note in part.notes if abs(note.start - start) < 0.05]
            self.assertTrue(voices, f"bar {bar + 1} has no harmony at all")
            self.assertLessEqual(len(voices), 4)
            chord = plan.chords[bar]
            self.assertTrue(all(pitch % 12 in chord.pcs for pitch in voices),
                            f"bar {bar + 1}: {voices} is not {chord.name()}")
            sung = max(note.pitch for note in line if abs(note.start - start) < 0.05)
            self.assertLess(max(voices), sung,
                            f"bar {bar + 1} sings on or over the line")

    def test_brass_sings_the_same_block(self):
        plan, line, part = self.arrange("queen", slug="brass")
        for bar in range(plan.bars):
            start = bar * plan.bar_len
            voices = [note.pitch for note in part.notes if abs(note.start - start) < 0.05]
            sung = max(note.pitch for note in line if abs(note.start - start) < 0.05)
            self.assertTrue(all(pitch < sung for pitch in voices),
                            f"bar {bar + 1}: {voices} against a lead of {sung}")

    def test_a_collision_moves_a_voice_down_and_not_over_the_singer(self):
        """A line note inside the block's register pushes that voice down an octave."""
        low = [arrange.fb.Note(pitch=60, start=0.0, dur=4.0, velocity=96)]
        plan2, part2, *_ = arrange.arrange_for_role(
            [*low, arrange.fb.Note(pitch=72, start=4.0, dur=4.0, velocity=96)],
            96.0, 4.0, 2, "harmony", instruments.INSTRUMENTS["brass"],
            style="queen", existing=low)
        for bar in range(plan2.bars):
            start = bar * plan2.bar_len
            voices = [note.pitch for note in part2.notes if abs(note.start - start) < 0.05]
            self.assertTrue(all(pitch < 72 for pitch in voices),
                            f"bar {bar + 1}: {voices} reaches the singer")

    def test_a_low_line_keeps_every_voice_under_it(self):
        """The last pass moves a colliding voice down, never over the singer."""
        _plan, line, part = self.arrange("queen",
                                        line_pitches=(48, 50, 52, 55, 57, 59),
                                        slug="strings")
        for note in part.notes:
            sung = max(other.pitch for other in line
                       if other.start < note.start + note.dur
                       and other.start + other.dur > note.start)
            self.assertLess(note.pitch, sung,
                            f"{note.pitch} at {note.start:.2f} reaches a lead of {sung}")
        bar_one = [note.pitch for note in part.notes if abs(note.start) < 0.05]
        self.assertEqual(len(bar_one), len(set(bar_one)),
                         f"{bar_one}: two voices on one note")

    def test_the_old_styles_are_untouched(self):
        """Only the choir texture is new: a pad still voices the way it did."""
        _plan, _line, part = self.arrange("pad")
        self.assertTrue(part.notes, "the pad stopped playing")

    def test_loud_choir_rearticulates_on_second_half_phrase_arrival(self):
        line = []
        for bar in range(8):
            # Quiet first 4 bars, busy loud last 4 bars with fresh beat-2 phrase note
            if bar < 4:
                line.append(arrange.fb.Note(pitch=72, start=bar * 4.0, dur=4.0, velocity=70))
            else:
                base = bar * 4.0
                line.extend(
                    arrange.fb.Note(pitch=72 + (step % 2) * 2,
                                    start=base + step * 0.5, dur=0.4, velocity=112)
                    for step in range(4)
                )
                line.append(arrange.fb.Note(pitch=74, start=base + 2.0, dur=1.5, velocity=115))
        plan, part, _probs, findings, _style = arrange.arrange_for_role(
            line, 96.0, 4.0, 8, "harmony", instruments.INSTRUMENTS["strings"], style="queen")
        loud_bar = next(b for b in range(4, 8) if plan.section_of(b).energy >= 0.7)
        onsets = {round(n.start, 2) for n in part.notes
                  if loud_bar * 4.0 - 0.05 <= n.start < (loud_bar + 1) * 4.0 - 0.05}
        self.assertGreaterEqual(len(onsets), 2, f"bar {loud_bar + 1}: onsets={sorted(onsets)}")
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
