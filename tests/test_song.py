"""Song mode: one band flowing through many sections, verse to chorus to bridge."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import arrange, band, cli, song
from humppa import fretboard as fb


def demo_line():
    return arrange.melody_of([fb.Note(pitch=n.pitch, start=n.start, dur=n.dur,
                                      velocity=n.velocity)
                            for n in cli.demo_line().tracks[0].notes])


def section_line(line, start_bar, end_bar, bar_len=4.0):
    start = start_bar * bar_len
    end = end_bar * bar_len
    return [fb.Note(pitch=n.pitch, start=n.start - start, dur=n.dur,
                    velocity=n.velocity)
            for n in line if start <= n.start < end]


class ArrangeSongTest(unittest.TestCase):
    def setUp(self):
        self.line = demo_line()

    def test_arranges_a_song_with_zero_clashes(self):
        my_song = song.Song(sections=[
            song.Section(line=section_line(self.line, 0, 4),
                         bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=section_line(self.line, 4, 8),
                         bars=4, name="chorus", energy=0.85, fill=False),
        ])
        arranged = song.arrange_song(my_song)
        self.assertEqual(arranged.findings, [], arranged.take.name)
        # 8 bars total, the band wrote through both sections
        for role in ("bass", "rhythm", "harmony", "drums"):
            self.assertTrue(arranged.notes(role), role)

    def test_parts_flow_across_sections(self):
        """Notes exist in every section, not just the first."""
        my_song = song.Song(sections=[
            song.Section(line=section_line(self.line, 0, 4),
                         bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=section_line(self.line, 4, 8),
                         bars=4, name="chorus", energy=0.85, fill=False),
        ])
        arranged = song.arrange_song(my_song)
        for role in ("bass", "rhythm", "harmony", "drums"):
            notes = arranged.notes(role)
            first_half = [n for n in notes if n.start < 16.0]
            second_half = [n for n in notes if n.start >= 16.0]
            self.assertTrue(first_half, f"{role} has nothing in the verse")
            self.assertTrue(second_half, f"{role} has nothing in the chorus")

    def test_every_section_take_arranges_cleanly(self):
        """Each section's take arranges without clashes on the demo."""
        for verse_take in range(len(band.TAKES)):
            for chorus_take in range(len(band.TAKES)):
                my_song = song.Song(sections=[
                    song.Section(line=section_line(self.line, 0, 4),
                                 bars=4, name="verse", take=verse_take,
                                 energy=0.45, fill=True),
                    song.Section(line=section_line(self.line, 4, 8),
                                 bars=4, name="chorus", take=chorus_take,
                                 energy=0.85, fill=False),
                ])
                arranged = song.arrange_song(my_song)
                self.assertEqual(arranged.findings, [],
                                 f"verse={band.TAKES[verse_take].name} "
                                 f"chorus={band.TAKES[chorus_take].name}")


if __name__ == "__main__":
    unittest.main()
