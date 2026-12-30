"""The drums button and the band write one part, on any line, not just the demo."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import arrange, drummap, instruments, parts
from humppa import band as bandmod
from humppa import fretboard as fb
from humppa.harmony import Chord
from humppa.plan import Plan, build_sections
from humppa.styles import style_for

BPM = 96.0
BAR_LEN = 4.0
BARS = 8


def dense_low_line(seed):
    """A busy line in the bass's own register: what the demo is not."""
    rng = random.Random(seed)
    notes = []
    beat = 0.0
    while beat < BARS * BAR_LEN - 1:
        pitch = rng.choice([28, 31, 33, 35, 36, 38, 40, 43, 45])
        dur = rng.choice([0.25, 0.5, 0.75, 1.0])
        notes.append(fb.Note(pitch=pitch, start=beat, dur=dur, velocity=96))
        beat += rng.choice([0.25, 0.5, 0.5, 0.75, 1.0])
    return notes


def whole(notes):
    return sorted((n.pitch, round(n.start, 4), round(n.dur, 4), n.velocity) for n in notes)


class Parity(unittest.TestCase):
    def test_the_two_paths_agree_on_a_dense_low_line(self):
        for seed in range(12):
            line = dense_low_line(seed)
            arranged = bandmod.arrange_band(line, BPM, BAR_LEN, BARS, humanise=0.0)
            _plan, part, _problems, _findings, _style = arrange.arrange_for_role(
                line, BPM, BAR_LEN, BARS, "drums", instruments.INSTRUMENTS["drum-kit"],
                humanise=0.0)
            self.assertEqual(whole(part.notes), whole(arranged.notes("drums")),
                             f"line seed {seed}")


class Silence(unittest.TestCase):
    def make_plan(self):
        sections = build_sections(BARS)
        for section in sections:
            section.energy = 0.9
        return Plan(bpm=BPM, bar_len=BAR_LEN, bars=BARS, tonic=9, mode="minor",
                    sections=sections, chords=[Chord(9, "m")] * BARS)

    def test_no_bass_at_all_is_the_same_as_no_bass_argument(self):
        # an empty list is a part with nothing in it, not a bass that leaves
        # every gap open: the answer rule was writing four extra kicks
        style = style_for("drum-kit", "rock")
        with_none = parts.drums_part(self.make_plan(), style, drummap.GM, bass=None)
        with_empty = parts.drums_part(self.make_plan(), style, drummap.GM, bass=[])
        self.assertEqual(whole(with_none.notes), whole(with_empty.notes))

    def test_an_empty_bass_writes_no_answers(self):
        style = style_for("drum-kit", "rock")
        plan = self.make_plan()
        parts.drums_part(plan, style, drummap.GM, bass=[])
        self.assertEqual([d for d in plan.decisions if d.kind == "groove"], [])


if __name__ == "__main__":
    unittest.main()
