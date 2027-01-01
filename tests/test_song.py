"""Song mode: one band flowing through many sections, verse to chorus to bridge."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import band, cli, song
from humppa import fretboard as fb


def demo_line():
    return [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in cli.demo_line().tracks[0].notes]


class ArrangeSongTest(unittest.TestCase):
    def setUp(self):
        self.line = demo_line()

    def test_arranges_a_song_with_zero_clashes(self):
        my_song = song.Song(sections=[
            song.Section(line=self.line, bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=self.line, bars=4, name="chorus", energy=0.85, fill=False),
        ])
        arranged = song.arrange_song(my_song)
        self.assertEqual(arranged.findings, [], arranged.take.name)
        # 8 bars total, the band wrote through both sections
        for role in ("bass", "rhythm", "harmony", "drums"):
            self.assertTrue(arranged.notes(role), role)

    def test_parts_flow_across_sections(self):
        """Notes exist in every section, not just the first."""
        my_song = song.Song(sections=[
            song.Section(line=self.line, bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=self.line, bars=4, name="chorus", energy=0.85, fill=False),
        ])
        arranged = song.arrange_song(my_song)
        for role in ("bass", "rhythm", "harmony", "drums"):
            notes = arranged.notes(role)
            first_half = [n for n in notes if n.start < 16.0]
            second_half = [n for n in notes if n.start >= 16.0]
            self.assertTrue(first_half, f"{role} has nothing in the verse")
            self.assertTrue(second_half, f"{role} has nothing in the chorus")

    def test_every_take_works_on_a_song(self):
        """Each take arranges the song without clashes."""
        my_song = song.Song(sections=[
            song.Section(line=self.line, bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=self.line, bars=4, name="chorus", energy=0.85, fill=False),
        ])
        arranged = song.arrange_song(my_song)
        from humppa import band as bandmod
        combined = [fb.Note(pitch=n.pitch, start=n.start + i * 16.0,
                            dur=n.dur, velocity=n.velocity)
                    for i in range(2) for n in self.line]
        for take in range(len(band.TAKES)):
            played = bandmod.arrange_band(
                combined, 96.0, 4.0, 8, plan=arranged.plan, take=take, loops=False)
            self.assertEqual(played.findings, [], f"take {take}: {played.take.name}")


if __name__ == "__main__":
    unittest.main()
