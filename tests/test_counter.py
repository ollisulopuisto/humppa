"""When the line you played is the bass, something has to own the top.

A bassline is not a tune: it leaves the top of the arrangement empty, and a band
with no top line sounds like a backing track waiting for someone. The counter
answers the bass the way the drums already do, in the gaps the line leaves,
once per phrase.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import band as bandmod
from humppa import cli, counter, smf
from humppa import fretboard as fb


def bass_line(bars=8):
    """A bassline: root, third and fifth of A minor, with the last beat free.

    The free beat is the point: it is the gap the counter is supposed to fill.
    """
    notes = []
    for bar in range(bars):
        start = bar * 4.0
        for beat, pitch in ((0.0, 33), (1.0, 36), (2.0, 40)):
            notes.append(fb.Note(pitch=pitch, start=start + beat, dur=0.5, velocity=96))
    return notes


def crowded_line(bars=8):
    """A line with no gaps at all: every half beat is taken."""
    return [fb.Note(pitch=33 + (step % 3) * 3, start=bar * 4.0 + step * 0.5,
                    dur=0.5, velocity=96)
            for bar in range(bars) for step in range(8)]


def sung_line():
    raw = cli.demo_line().tracks[0].notes
    return [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
            for n in raw]


class WhichLine(unittest.TestCase):
    def test_a_line_under_g3_is_the_bass(self):
        """Below G3 the line is the bottom of the song, and the top is free."""
        self.assertTrue(counter.is_bass_line(bass_line()))

    def test_a_sung_line_is_not_the_bass(self):
        """The demo line is a tune; nothing should be written over it."""
        self.assertFalse(counter.is_bass_line(sung_line()))

    def test_an_empty_line_is_not_the_bass(self):
        self.assertFalse(counter.is_bass_line([]))


class TheAnswer(unittest.TestCase):
    def band(self, line=None, bars=8):
        return bandmod.arrange_band(line or bass_line(), 96.0, 4.0, bars,
                                    humanise=0.0)

    def test_a_bass_line_gets_a_counter(self):
        """A band written around a bassline has a top line."""
        arranged = self.band()
        self.assertIn("lead", arranged.parts)
        self.assertTrue(arranged.notes("lead"))

    def test_a_sung_line_gets_no_counter(self):
        """The line is the melody already; a second tune would fight it."""
        arranged = self.band(sung_line(), bars=4)
        self.assertNotIn("lead", arranged.parts)

    def test_a_sung_line_that_rests_gets_no_answer(self):
        """A tune with a rest in it is still a tune: the counter is for basslines.

        The demo line never rests for a whole beat, so the register gate went
        untested until a line that does rest, and sits in the sung register,
        was played through the same code.
        """
        line = []
        for bar in range(8):
            start = bar * 4.0
            for beat, pitch in ((0.0, 64), (1.0, 67), (2.0, 72)):
                line.append(fb.Note(pitch=pitch, start=start + beat,
                                    dur=0.5, velocity=96))
        arranged = bandmod.arrange_band(line, 96.0, 4.0, 8, humanise=0.0)
        self.assertEqual(arranged.notes("lead"), [])
        self.assertNotIn("lead", arranged.plan.bands)

    def test_every_answer_lands_where_the_line_is_silent(self):
        """Call and answer: the counter speaks when the bass has stopped."""
        arranged = self.band()
        line = bass_line()
        for note in arranged.notes("lead"):
            sounding = [n for n in line if n.start <= note.start < n.start + n.dur]
            self.assertEqual(sounding, [], f"the counter plays over the line at {note.start}")
            just_before = [n for n in line if 0 < note.start - n.start < 0.25]
            self.assertEqual(just_before, [],
                             f"the counter steps on the line at {note.start}")

    def test_one_answer_per_bar(self):
        """The drums answer once per bar, and the counter answers once per phrase."""
        arranged = self.band()
        for bar in range(8):
            starts = [n.start for n in arranged.notes("lead")
                      if bar * 4.0 <= n.start < (bar + 1) * 4.0]
            if not starts:
                continue
            self.assertLess(max(starts) - min(starts), 1.0,
                            f"bar {bar + 1} has more than one answer in it")

    def test_the_counter_sits_above_the_line(self):
        """An answer under the bass is not an answer, it is a second bass."""
        arranged = self.band()
        top = max(n.pitch for n in bass_line())
        for note in arranged.notes("lead"):
            self.assertGreater(note.pitch, top)

    def test_the_counter_is_in_the_key(self):
        """Every note of the answer is a chord tone of the bar it is in."""
        arranged = self.band()
        for note in arranged.notes("lead"):
            bar = int(note.start // 4.0)
            chord = arranged.plan.chords[bar]
            self.assertIn(note.pitch % 12, chord.pcs,
                          f"{fb.pitch_name(note.pitch)} is not in {chord.name}")

    def test_the_plan_says_why_the_counter_spoke(self):
        """A rule that writes a part says so in the plan sheet."""
        arranged = self.band()
        said = [d for d in arranged.plan.decisions if d.kind == "counter"]
        self.assertTrue(said)
        self.assertIn("gap", said[0].why)

    def test_a_line_with_no_gaps_gets_no_answer(self):
        """Nothing to answer into means no answer."""
        arranged = self.band(crowded_line())
        self.assertEqual(arranged.notes("lead"), [])

    def test_the_same_line_gives_the_same_answer(self):
        first = self.band().notes("lead")
        second = self.band().notes("lead")
        self.assertEqual([(n.pitch, n.start) for n in first],
                         [(n.pitch, n.start) for n in second])


class BothWaysIn(unittest.TestCase):
    def test_the_file_writes_the_counter_the_band_writes(self):
        """One arrangement, whether it goes to a file or into Live."""
        arranged = bandmod.arrange_band(bass_line(), 96.0, 4.0, 8, humanise=0.0)
        out = tempfile.mkdtemp()
        source = os.path.join(out, "bass.mid")
        target = os.path.join(out, "band.mid")
        line = smf.Track(name="Line", channel=3,
                         notes=[smf.RawNote(n.pitch, n.start, n.dur, n.velocity, 3)
                                for n in bass_line()])
        smf.write(source, smf.MidiFile(ppq=480, tempo=96.0, tracks=[line]))
        self.assertEqual(cli.main(["--in", source, "--out", target]), 0)
        written = smf.read(target)
        tracks = [t for t in written.tracks if t.name == "Counter"]
        self.assertEqual(len(tracks), 1, [t.name for t in written.tracks])
        mine = sorted((n.pitch, round(n.start, 3)) for n in arranged.notes("lead"))
        theirs = sorted((n.pitch, round(n.start, 3)) for n in tracks[0].notes)
        self.assertEqual(theirs, mine)


if __name__ == "__main__":
    unittest.main()
