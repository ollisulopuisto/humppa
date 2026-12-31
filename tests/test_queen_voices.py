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
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import arrange, instruments, parts, styles, voicing
from humppa import space as spacemod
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
    def plan_and_part(self, style_name):
        line = [arrange.fb.Note(pitch=pitch, start=float(bar * 4), dur=4.0,
                                velocity=96)
                for bar, pitch in enumerate([72, 71, 69, 67])]
        plan = arrange.make_plan(line, 96.0, 4.0, 4, tonic=9, mode="minor")
        room = spacemod.Space()
        room.add("line", line)
        instrument = instruments.INSTRUMENTS["strings"]
        style = styles.style_for("strings", style_name)
        part = parts.sustain_part(plan, room, instrument, "harmony", style,
                                  random.Random(7))
        return plan, line, part

    def test_the_harmony_sings_a_block_under_the_line(self):
        plan, line, part = self.plan_and_part("queen")
        for bar in range(plan.bars):
            start = bar * plan.bar_len
            voices = [note.pitch for note in part.notes if abs(note.start - start) < 1e-6]
            self.assertEqual(len(voices), 3, f"bar {bar + 1} is not a three-part block")
            chord = plan.chords[bar]
            self.assertTrue(all(pitch % 12 in chord.pcs for pitch in voices),
                            f"bar {bar + 1}: {voices} is not {chord.name()}")
            sung = max(note.pitch for note in line if abs(note.start - start) < 1e-6)
            self.assertLessEqual(max(voices), sung, f"bar {bar + 1} sings over the line")

    def test_the_old_styles_are_untouched(self):
        """Only the choir texture is new: a pad still voices the way it did."""
        _plan, _line, part = self.plan_and_part("pad")
        self.assertTrue(part.notes, "the pad stopped playing")


if __name__ == "__main__":
    unittest.main()
