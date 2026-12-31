"""Every take of a tune as files, for listening to without Live."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import band, cli, smf, takes
from humppa import fretboard as fb


class TakesToFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = os.path.join(folder.name, "new", "takes")

    def run_takes(self, *args):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = takes.main([*args, "--out-dir", self.out])
        return code, said.getvalue()

    def test_one_file_a_take_in_order_and_each_a_whole_band(self):
        code, said = self.run_takes("--demo")
        self.assertEqual(code, 0)
        self.assertEqual(sorted(os.listdir(self.out)),
                         [f"{n} {take.name}.mid" for n, take in enumerate(band.TAKES, 1)])
        heard = set()
        for name in os.listdir(self.out):
            midi = smf.read(os.path.join(self.out, name))
            self.assertEqual(midi.tempo, cli.demo_line().tempo)
            named = {track.name: track for track in midi.tracks if track.notes}
            self.assertTrue({"Line", "Bass", "Guitar", "Keys", "Drums"} <= set(named), name)
            heard.add(tuple((n.pitch, round(n.start, 2)) for n in named["Guitar"].notes))
        self.assertEqual(len(heard), len(band.TAKES))
        for take in band.TAKES:
            self.assertIn(take.note, said)

    def test_a_take_file_is_the_band_live_writes(self):
        """A take file is a preview of the press, so it has to be the same band.

        Live plays the arrangement looping: the last bar goes back into the first
        and takes the fill that leads there. Written without that, the bass ends
        on the wrong note and the drums lose their last kick and snare to a fill
        that never comes, which is a different band from the one he hears.
        """
        self.assertEqual(self.run_takes("--demo")[0], 0)
        line = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
                for n in cli.demo_line().tracks[0].notes]
        for number, take in enumerate(band.TAKES, 1):
            played = band.arrange_band(line, 96.0, 4.0, 16, metre=(4, 4),
                                       take=number - 1, loops=True)
            written = smf.read(os.path.join(self.out, f"{number} {take.name}.mid"))
            named = {track.name: track for track in written.tracks if track.notes}
            for role, name in takes.NAMES.items():
                if role not in played.parts:
                    continue
                # the file is on a tick grid, so a hundredth of a beat is as
                # close as a written note and a played one can be compared
                self.assertEqual(
                    sorted((n.pitch, round(n.start, 2)) for n in named[name].notes),
                    sorted((n.pitch, round(n.start, 2))
                           for n in played.parts[role].part.notes),
                    f"take {number} {take.name}: the {role} file is not the band Live plays")

    def test_a_tune_of_your_own_keeps_its_metre(self):
        tune = os.path.join(os.path.dirname(os.path.dirname(self.out)), "waltz.mid")
        line = smf.Track(name="tune", notes=[smf.RawNote(60 + n % 5, float(n), 1.0, 90, 0)
                                             for n in range(12)])
        smf.write(tune, smf.MidiFile(tempo=140.0, signature=(3, 4), tracks=[line]))
        self.assertEqual(self.run_takes("--in", tune)[0], 0)
        for name in os.listdir(self.out):
            midi = smf.read(os.path.join(self.out, name))
            self.assertEqual((midi.signature, round(midi.tempo)), ((3, 4), 140))

    def test_a_file_that_is_not_there_is_said_in_words(self):
        code, said = self.run_takes("--in", "/nowhere.mid")
        self.assertEqual(code, 1)
        self.assertIn("cannot read", said)


if __name__ == "__main__":
    unittest.main()
