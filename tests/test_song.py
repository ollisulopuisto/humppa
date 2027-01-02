"""Song mode: one band flowing through many sections, verse to chorus to bridge."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from humppa import arrange, band, cli, smf, song, song_cli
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

    def test_modulation_between_sections_arranges_cleanly(self):
        """A song that changes key from A minor to C major to F major."""
        my_song = song.Song(sections=[
            song.Section(line=section_line(self.line, 0, 4),
                         bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=section_line(self.line, 4, 8),
                         bars=4, name="chorus", energy=0.85, fill=True,
                         key_change=(0, "major")),       # modulate to C major
            song.Section(line=section_line(self.line, 8, 12),
                         bars=4, name="bridge", energy=0.60, fill=True,
                         key_change=(5, "major")),       # modulate to F major
            song.Section(line=section_line(self.line, 12, 16),
                         bars=4, name="chorus", energy=0.85, fill=False),
        ])
        arranged = song.arrange_song(my_song)
        self.assertEqual(arranged.findings, [], arranged.take.name)
        # chords change key across sections: bar 1 is F in A minor but G in C major
        chords = [c.name() for c in arranged.plan.chords]
        self.assertNotEqual(chords[1], chords[5], "chorus modulates to a new key")
        # bridge is in F major: bar 9 should be a chord from F major's pool
        bridge_chord = chords[9]
        self.assertIn(bridge_chord, ("F", "Gm", "Am", "Bb", "C", "Dm", "Edim"),
                      f"bridge chord {bridge_chord} not in F major")

    def test_section_specific_instruments(self):
        """A section can override the default instrument for any role."""
        my_song = song.Song(sections=[
            song.Section(line=section_line(self.line, 0, 4),
                         bars=4, name="verse", energy=0.45, fill=True),
            song.Section(line=section_line(self.line, 4, 8),
                         bars=4, name="chorus", energy=0.85, fill=False,
                         instruments={"harmony": "organ",
                                      "rhythm": "acoustic-guitar"}),
        ])
        arranged = song.arrange_song(my_song)
        self.assertEqual(arranged.findings, [], arranged.take.name)
        # the song arranges without clashes even with instrument overrides
        self.assertTrue(arranged.notes("rhythm"), "rhythm has notes")
        self.assertTrue(arranged.notes("harmony"), "harmony has notes")

    def test_arrange_band_uses_instrument_overrides(self):
        """arrange_band respects instrument_overrides for each role."""
        overrides = {"harmony": "organ", "rhythm": "acoustic-guitar"}
        arranged = band.arrange_band(
            self.line, 96.0, 4.0, 4, take=0, loops=False,
            instrument_overrides=overrides)
        self.assertEqual(arranged.findings, [], arranged.take.name)
        harmony = arranged.parts["harmony"]
        self.assertEqual(harmony.instrument.slug, "organ")
        rhythm = arranged.parts["rhythm"]
        self.assertEqual(rhythm.instrument.slug, "acoustic-guitar")

    def test_a_song_in_c_is_labelled_c_not_a(self):
        """C is pitch class 0, so a falsy test would mistake it for missing."""
        line = [fb.Note(pitch=pitch, start=float(bar * 4 + beat), dur=1.0,
                        velocity=100)
                for bar in range(2)
                for beat, pitch in enumerate((60, 64, 67, 72))]
        my_song = song.Song(sections=[
            song.Section(line=line, bars=2, name="verse", take=0)])
        arranged = song.arrange_song(my_song)
        self.assertEqual(arranged.plan.tonic, 0)
        self.assertEqual(arranged.plan.mode, "major")


class SongCommandTest(unittest.TestCase):
    def test_the_demo_song_keeps_strings_and_percussion(self):
        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, "song.mid")
            with contextlib.redirect_stdout(io.StringIO()):
                code = song_cli.main(["--demo", "--out", out])
            self.assertEqual(code, 0)
            written = smf.read(out)
        names = {track.name for track in written.tracks}
        self.assertIn("String Section", names)
        self.assertIn("Percussion", names)
        for track in written.tracks:
            if track.name in ("String Section", "Percussion"):
                self.assertTrue(track.notes, f"{track.name} has no notes")

    def test_input_file_sets_tempo_and_metre(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "in.mid")
            out = os.path.join(folder, "out.mid")
            notes = [smf.RawNote(60, beat, 1.0, 96, 3) for beat in (0, 3, 6, 9, 12, 15, 18, 21)]
            smf.write(source, smf.MidiFile(
                ppq=480, tempo=132.0, signature=(3, 4),
                tracks=[smf.Track(name="Line", channel=3, notes=notes)]))
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = song_cli.main(["--in", source, "--out", out])
            self.assertEqual(code, 0, said.getvalue())
            written = smf.read(out)
        self.assertAlmostEqual(written.tempo, 132.0, places=2)
        self.assertEqual(written.signature, (3, 4))
        self.assertIn("8 bars", said.getvalue())


if __name__ == "__main__":
    unittest.main()
