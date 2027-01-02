"""Twenty original lines for the listening bench, written for this repository.

Every line is composed here, so it is covered by the repository's MIT licence
and may be redistributed with the code. Together they cover slow and fast
tempi, 4/4, 3/4 and 7/8, major, minor and modal writing, sparse and busy
phrases, two basslines and two riffs.

Each line is a single melody (one note at a time) so the arranger hears the
same kind of input as a sung or played tune. Import `LINES`, or run this file
to print the table:

    python3 bench/lines.py
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli
from humppa import fretboard as fb


@dataclass(frozen=True)
class BenchLine:
    """One line to listen to: its notes, tempo, metre and what it exercises."""

    name: str
    description: str
    bpm: float
    signature: tuple[int, int]
    notes: tuple[fb.Note, ...]
    tags: tuple[str, ...] = ()

    @property
    def bar_len(self) -> float:
        """One bar in quarter-note beats, the way the arranger measures it."""
        numerator, denominator = self.signature
        return numerator * 4.0 / denominator

    @property
    def bars(self) -> int:
        if not self.notes:
            return 0
        length = max(note.end for note in self.notes)
        return max(1, math.ceil(length / self.bar_len - 1e-6))


def _seq(start: float, *items: tuple[str | None, float]) -> list[tuple[str | None, float, float]]:
    """Turn (pitch or rest, duration) pairs into (pitch, start, duration)."""
    out = []
    beat = start
    for pitch, duration in items:
        out.append((pitch, beat, duration))
        beat += duration
    return out


def _notes(*parts: list[tuple[str | None, float, float]]) -> tuple[fb.Note, ...]:
    return tuple(
        fb.Note(pitch=cli.midi_pitch(pitch), start=start, dur=dur, velocity=96)
        for part in parts
        for pitch, start, dur in part
        if pitch is not None
    )


LINES: list[BenchLine] = [
    BenchLine(
        name="slow-ballad",
        description="C major, 4/4, 72 bpm; long notes and room to breathe",
        bpm=72.0,
        signature=(4, 4),
        tags=("slow", "major", "sparse"),
        notes=_notes(
            _seq(0, ("C4", 2), ("E4", 2), ("G4", 4)),
            _seq(8, ("E4", 2), ("D4", 2), ("C4", 4)),
            _seq(16, ("A4", 2), ("G4", 2), ("E4", 4)),
            _seq(24, ("F4", 2), ("E4", 2), ("D4", 2), ("C4", 2)),
        ),
    ),
    BenchLine(
        name="fast-reel",
        description="G major, 4/4, 168 bpm; running eighths with a lifted cadence",
        bpm=168.0,
        signature=(4, 4),
        tags=("fast", "major", "busy"),
        notes=_notes(
            _seq(0, ("G4", 0.5), ("A4", 0.5), ("B4", 1), ("D5", 0.5), ("B4", 0.5),
                 ("A4", 1)),
            _seq(4, ("G4", 0.5), ("B4", 0.5), ("D5", 1), ("E5", 0.5), ("D5", 0.5),
                 ("B4", 1)),
            _seq(8, ("C5", 0.5), ("B4", 0.5), ("A4", 1), ("G4", 0.5), ("A4", 0.5),
                 ("B4", 1)),
            _seq(12, ("A4", 0.5), ("G4", 0.5), ("F#4", 1), ("G4", 2)),
            _seq(16, ("D5", 0.5), ("E5", 0.5), ("D5", 1), ("B4", 0.5), ("C5", 0.5),
                 ("B4", 1)),
            _seq(20, ("A4", 0.5), ("B4", 0.5), ("C5", 1), ("B4", 0.5), ("A4", 0.5),
                 ("G4", 1)),
            _seq(24, ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("D5", 0.5), ("C5", 1),
                 ("B4", 1)),
            _seq(28, ("A4", 0.5), ("G4", 0.5), ("F#4", 1), ("G4", 1.5), (None, 0.5)),
        ),
    ),
    BenchLine(
        name="waltz-verse",
        description="Bb major, 3/4, 108 bpm; a lilting waltz phrase",
        bpm=108.0,
        signature=(3, 4),
        tags=("3/4", "major", "moderate"),
        notes=_notes(
            _seq(0, ("Bb4", 1), ("D5", 1), ("F5", 1)),
            _seq(3, ("D5", 2), ("C5", 1)),
            _seq(6, ("Bb4", 1), ("C5", 1), ("D5", 1)),
            _seq(9, ("A4", 2), ("F4", 1)),
            _seq(12, ("G4", 1), ("Bb4", 1), ("D5", 1)),
            _seq(15, ("C5", 2), ("A4", 1)),
            _seq(18, ("Bb4", 1), ("A4", 1), ("G4", 1)),
            _seq(21, ("F4", 1), ("D4", 1), ("Bb4", 1)),
        ),
    ),
    BenchLine(
        name="seven-eight-dance",
        description="E minor, 7/8, 132 bpm; 2+2+3 feel across the bar",
        bpm=132.0,
        signature=(7, 8),
        tags=("7/8", "minor", "busy"),
        notes=_notes(
            _seq(0, ("E4", 0.5), ("G4", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 0.5),
                 ("F#4", 0.5), ("E4", 0.5)),
            _seq(3.5, ("B4", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5),
                 ("G4", 0.5), ("F#4", 0.5), ("D4", 0.5)),
            _seq(7, ("E4", 0.5), ("F#4", 0.5), ("G4", 0.5), ("B4", 0.5),
                 ("C5", 0.5), ("B4", 0.5), ("G4", 0.5)),
            _seq(10.5, ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5), ("E4", 0.5),
                 ("D4", 0.5), ("E4", 1)),
            _seq(14, ("B4", 0.5), ("D5", 0.5), ("C5", 0.5), ("B4", 0.5),
                 ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5)),
            _seq(17.5, ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5),
                 ("B4", 0.5), ("A4", 0.5), ("G4", 0.5)),
            _seq(21, ("F#4", 0.5), ("A4", 0.5), ("B4", 0.5), ("A4", 0.5),
                 ("G4", 0.5), ("F#4", 0.5), ("E4", 0.5)),
            _seq(24.5, ("D4", 0.5), ("E4", 0.5), ("G4", 0.5), ("F#4", 0.5),
                 ("E4", 1.5)),
        ),
    ),
    BenchLine(
        name="minor-lament",
        description="A minor, 4/4, 80 bpm; descending sequence with a raised leading tone",
        bpm=80.0,
        signature=(4, 4),
        tags=("slow", "minor"),
        notes=_notes(
            _seq(0, ("A4", 1), ("C5", 1), ("B4", 1), ("A4", 1)),
            _seq(4, ("G4", 1), ("F4", 1), ("E4", 2)),
            _seq(8, ("E4", 1), ("G#4", 1), ("B4", 1), ("A4", 1)),
            _seq(12, ("G4", 1), ("F4", 1), ("E4", 2)),
            _seq(16, ("C5", 1), ("B4", 1), ("A4", 1), ("G4", 1)),
            _seq(20, ("F4", 1), ("E4", 1), ("D4", 2)),
            _seq(24, ("E4", 1), ("A4", 1), ("G#4", 1), ("B4", 1)),
            _seq(28, ("A4", 3), (None, 1)),
        ),
    ),
    BenchLine(
        name="major-anthem",
        description="D major, 4/4, 116 bpm; rising phrase that lands on the tonic",
        bpm=116.0,
        signature=(4, 4),
        tags=("major", "moderate"),
        notes=_notes(
            _seq(0, ("D4", 1), ("F#4", 1), ("A4", 1), ("D5", 1)),
            _seq(4, ("C#5", 1), ("B4", 1), ("A4", 2)),
            _seq(8, ("B4", 1), ("D5", 1), ("F#5", 1), ("E5", 1)),
            _seq(12, ("D5", 2), ("A4", 2)),
            _seq(16, ("F#4", 1), ("A4", 1), ("D5", 1), ("B4", 1)),
            _seq(20, ("A4", 1), ("G4", 1), ("F#4", 2)),
            _seq(24, ("E4", 1), ("G4", 1), ("B4", 1), ("A4", 1)),
            _seq(28, ("D4", 3), (None, 1)),
        ),
    ),
    BenchLine(
        name="dorian-walk",
        description="D Dorian, 4/4, 104 bpm; natural sixth over a minor tonic",
        bpm=104.0,
        signature=(4, 4),
        tags=("modal", "moderate"),
        notes=_notes(
            _seq(0, ("D4", 1), ("E4", 1), ("F4", 1), ("G4", 1)),
            _seq(4, ("A4", 1), ("B4", 1), ("A4", 2)),
            _seq(8, ("G4", 1), ("F4", 1), ("E4", 1), ("D4", 1)),
            _seq(12, ("E4", 2), ("C4", 2)),
            _seq(16, ("D4", 1), ("F4", 1), ("A4", 1), ("B4", 1)),
            _seq(20, ("C5", 1), ("B4", 1), ("A4", 2)),
            _seq(24, ("G4", 1), ("E4", 1), ("C4", 1), ("E4", 1)),
            _seq(28, ("D4", 3), (None, 1)),
        ),
    ),
    BenchLine(
        name="mixolydian-drive",
        description="G Mixolydian, 4/4, 140 bpm; flat seventh and a repeating motor",
        bpm=140.0,
        signature=(4, 4),
        tags=("modal", "fast"),
        notes=_notes(
            _seq(0, ("G4", 0.5), ("G4", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 1),
                 ("F4", 1)),
            _seq(4, ("G4", 0.5), ("G4", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 1),
                 ("G4", 1)),
            _seq(8, ("D5", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 1),
                 ("F4", 1)),
            _seq(12, ("E4", 1), ("F4", 1), ("G4", 2)),
            _seq(16, ("B4", 0.5), ("B4", 0.5), ("D5", 0.5), ("C5", 0.5), ("B4", 1),
                 ("A4", 1)),
            _seq(20, ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5), ("D5", 1),
                 ("C5", 1)),
            _seq(24, ("B4", 1), ("A4", 1), ("G4", 1), ("F4", 1)),
            _seq(28, ("G4", 2), ("D4", 2)),
        ),
    ),
    BenchLine(
        name="phrygian-dusk",
        description="E Phrygian, 4/4, 84 bpm; semitone above the tonic colours the cadence",
        bpm=84.0,
        signature=(4, 4),
        tags=("modal", "slow", "minor"),
        notes=_notes(
            _seq(0, ("E4", 2), ("F4", 1), ("E4", 1)),
            _seq(4, ("D4", 2), ("C4", 1), ("B3", 1)),
            _seq(8, ("E4", 2), ("G4", 1), ("F4", 1)),
            _seq(12, ("E4", 2), ("D4", 2)),
            _seq(16, ("A4", 2), ("G4", 1), ("F4", 1)),
            _seq(20, ("E4", 1), ("F4", 1), ("G4", 1), ("A4", 1)),
            _seq(24, ("G4", 2), ("F4", 1), ("E4", 1)),
            _seq(28, ("B3", 1), ("D4", 1), ("E4", 2)),
        ),
    ),
    BenchLine(
        name="lydian-haze",
        description="F Lydian, 4/4, 96 bpm; raised fourth floating over the tonic",
        bpm=96.0,
        signature=(4, 4),
        tags=("modal", "sparse"),
        notes=_notes(
            _seq(0, ("F4", 2), ("A4", 2), ("B4", 3), (None, 1)),
            _seq(8, ("C5", 2), ("A4", 2), ("G4", 3), (None, 1)),
            _seq(16, ("F4", 2), ("B4", 2), ("D5", 2), ("C5", 2)),
            _seq(24, ("A4", 2), ("G4", 2), ("F4", 4)),
        ),
    ),
    BenchLine(
        name="sparse-hymn",
        description="Eb major, 4/4, 60 bpm; mostly whole and half notes, few onsets",
        bpm=60.0,
        signature=(4, 4),
        tags=("slow", "major", "sparse"),
        notes=_notes(
            _seq(0, ("Eb4", 2), ("G4", 2)),
            _seq(4, ("Bb4", 4)),
            _seq(8, ("Ab4", 2), ("G4", 2)),
            _seq(12, ("F4", 4)),
            _seq(16, ("G4", 2), ("Bb4", 2)),
            _seq(20, ("C5", 2), ("Bb4", 2)),
            _seq(24, ("Ab4", 2), ("G4", 2)),
            _seq(28, ("Eb4", 4)),
        ),
    ),
    BenchLine(
        name="busy-patter",
        description="C minor, 4/4, 150 bpm; sixteenth runs and little rests",
        bpm=150.0,
        signature=(4, 4),
        tags=("fast", "minor", "busy"),
        notes=_notes(
            _seq(0, ("C5", 0.25), ("Eb5", 0.25), ("D5", 0.5), ("C5", 0.25),
                 ("Bb4", 0.25), ("G4", 0.5), ("Bb4", 0.5), ("C5", 0.5),
                 ("G4", 1)),
            _seq(4, ("Ab4", 0.25), ("G4", 0.25), ("F4", 0.5), ("Eb4", 0.5),
                 ("F4", 0.25), ("G4", 0.25), ("Ab4", 0.5), ("G4", 0.5),
                 ("Eb4", 1)),
            _seq(8, ("C5", 0.25), ("D5", 0.25), ("Eb5", 0.5), ("G5", 0.5),
                 ("F5", 0.25), ("Eb5", 0.25), ("D5", 0.5), ("C5", 0.5),
                 ("Bb4", 1)),
            _seq(12, ("Ab4", 0.5), ("Bb4", 0.5), ("C5", 0.5), ("D5", 0.5),
                 ("Eb5", 0.5), ("D5", 0.5), ("C5", 0.5), ("G4", 0.5)),
            _seq(16, ("G4", 0.25), ("Ab4", 0.25), ("G4", 0.5), ("F4", 0.5),
                 ("Eb4", 0.5), ("D4", 0.5), ("Eb4", 0.5), ("F4", 0.5),
                 ("G4", 0.5)),
            _seq(20, ("C5", 0.25), ("Eb5", 0.25), ("D5", 0.5), ("C5", 0.5),
                 ("Bb4", 0.5), ("Ab4", 0.5), ("G4", 0.5), ("F4", 0.5)),
            _seq(24, ("Eb4", 0.5), ("G4", 0.5), ("Bb4", 0.5), ("Ab4", 0.5),
                 ("G4", 0.25), ("F4", 0.25), ("Eb4", 0.5), ("D4", 0.5),
                 ("Eb4", 0.5)),
            _seq(28, ("G4", 0.5), ("Bb4", 0.5), ("C5", 0.5), ("Eb5", 0.5),
                 ("D5", 0.5), ("C5", 0.5), ("G4", 0.5), ("C4", 0.5)),
        ),
    ),
    BenchLine(
        name="bass-walk",
        description="F major walking bassline, 4/4, 120 bpm; A2 to F3, quarter notes",
        bpm=120.0,
        signature=(4, 4),
        tags=("bassline", "major"),
        notes=_notes(
            _seq(0, ("F2", 1), ("A2", 1), ("C3", 1), ("D3", 1)),
            _seq(4, ("E3", 1), ("D3", 1), ("C3", 1), ("A2", 1)),
            _seq(8, ("Bb2", 1), ("D3", 1), ("F3", 1), ("E3", 1)),
            _seq(12, ("D3", 1), ("C3", 1), ("B2", 1), ("C3", 1)),
            _seq(16, ("F2", 1), ("A2", 1), ("C3", 1), ("D3", 1)),
            _seq(20, ("Eb3", 1), ("D3", 1), ("C3", 1), ("Bb2", 1)),
            _seq(24, ("A2", 1), ("C3", 1), ("D3", 1), ("C3", 1)),
            _seq(28, ("Bb2", 1), ("G2", 1), ("C3", 1), ("F2", 1)),
        ),
    ),
    BenchLine(
        name="bass-ballad",
        description="D minor bassline, 3/4, 76 bpm; long roots and fifths",
        bpm=76.0,
        signature=(3, 4),
        tags=("3/4", "bassline", "minor", "slow"),
        notes=_notes(
            _seq(0, ("D3", 2), ("A2", 1)),
            _seq(3, ("D3", 1), ("F3", 2)),
            _seq(6, ("Bb2", 2), ("F2", 1)),
            _seq(9, ("Bb2", 1), ("D3", 2)),
            _seq(12, ("G2", 2), ("D3", 1)),
            _seq(15, ("G2", 1), ("Bb2", 2)),
            _seq(18, ("A2", 2), ("E3", 1)),
            _seq(21, ("A2", 1), ("C#3", 1), ("D3", 1)),
        ),
    ),
    BenchLine(
        name="rock-riff",
        description="E minor riff, 4/4, 128 bpm; low syncopated pentatonic figure",
        bpm=128.0,
        signature=(4, 4),
        tags=("riff", "minor"),
        notes=_notes(
            _seq(0, ("E3", 0.5), (None, 0.5), ("E3", 0.5), ("G3", 0.5),
                 ("E3", 0.5), (None, 0.5), ("D3", 0.5), ("E3", 0.5)),
            _seq(4, ("E3", 0.5), (None, 0.5), ("E3", 0.5), ("A3", 0.5),
                 ("E3", 0.5), (None, 0.5), ("G3", 0.5), ("E3", 0.5)),
            _seq(8, ("E3", 0.5), (None, 0.5), ("E3", 0.5), ("G3", 0.5),
                 ("E3", 0.5), (None, 0.5), ("D3", 0.5), ("E3", 0.5)),
            _seq(12, ("G3", 0.5), ("A3", 0.5), ("Bb3", 0.5), ("A3", 0.5),
                 ("G3", 0.5), ("E3", 0.5), ("D3", 1)),
            _seq(16, ("E3", 0.5), (None, 0.5), ("E3", 0.5), ("G3", 0.5),
                 ("E3", 0.5), (None, 0.5), ("D3", 0.5), ("E3", 0.5)),
            _seq(20, ("E3", 0.5), (None, 0.5), ("E3", 0.5), ("A3", 0.5),
                 ("E3", 0.5), (None, 0.5), ("G3", 0.5), ("E3", 0.5)),
            _seq(24, ("E3", 0.5), (None, 0.5), ("E3", 0.5), ("G3", 0.5),
                 ("E3", 0.5), (None, 0.5), ("D3", 0.5), ("E3", 0.5)),
            _seq(28, ("G3", 0.5), ("F#3", 0.5), ("E3", 0.5), ("D3", 0.5),
                 ("E3", 2)),
        ),
    ),
    BenchLine(
        name="blues-riff",
        description="A blues riff, 4/4, 100 bpm; flat fifth, swing-ready syncopation",
        bpm=100.0,
        signature=(4, 4),
        tags=("riff", "modal"),
        notes=_notes(
            _seq(0, ("A3", 0.5), ("C4", 0.5), ("D4", 0.5), ("C4", 0.5),
                 ("A3", 0.5), ("C4", 0.5), ("Eb4", 0.5), ("D4", 0.5)),
            _seq(4, ("A3", 0.5), ("C4", 0.5), ("D4", 0.5), ("Eb4", 0.5),
                 ("D4", 1), ("C4", 1)),
            _seq(8, ("A3", 0.5), ("C4", 0.5), ("D4", 0.5), ("C4", 0.5),
                 ("A3", 0.5), ("C4", 0.5), ("Eb4", 0.5), ("D4", 0.5)),
            _seq(12, ("A3", 0.5), ("C4", 0.5), ("D4", 0.5), ("E4", 0.5),
                 ("D4", 1), ("A3", 1)),
            _seq(16, ("C4", 0.5), ("D4", 0.5), ("Eb4", 0.5), ("E4", 0.5),
                 ("D4", 0.5), ("C4", 0.5), ("A3", 1)),
            _seq(20, ("A3", 0.5), ("C4", 0.5), ("D4", 0.5), ("C4", 0.5),
                 ("A3", 0.5), ("G3", 0.5), ("A3", 1)),
            _seq(24, ("E4", 0.5), ("D4", 0.5), ("C4", 0.5), ("D4", 0.5),
                 ("Eb4", 0.5), ("D4", 0.5), ("C4", 0.5), ("A3", 0.5)),
            _seq(28, ("A3", 0.5), ("C4", 0.5), ("D4", 0.5), ("C4", 0.5),
                 ("A3", 2)),
        ),
    ),
    BenchLine(
        name="fast-minor-chase",
        description="D minor, 4/4, 176 bpm; quick sixteenth and eighth runs",
        bpm=176.0,
        signature=(4, 4),
        tags=("fast", "minor", "busy"),
        notes=_notes(
            _seq(0, ("D4", 0.25), ("E4", 0.25), ("F4", 0.25), ("G4", 0.25),
                 ("A4", 0.5), ("G4", 0.5), ("F4", 0.5), ("E4", 0.5),
                 ("D4", 1)),
            _seq(4, ("A4", 0.25), ("Bb4", 0.25), ("A4", 0.25), ("G4", 0.25),
                 ("F4", 0.5), ("E4", 0.5), ("D4", 0.5), ("C4", 0.5),
                 ("D4", 1)),
            _seq(8, ("F4", 0.25), ("G4", 0.25), ("A4", 0.25), ("Bb4", 0.25),
                 ("C5", 0.5), ("Bb4", 0.5), ("A4", 0.5), ("G4", 0.5),
                 ("F4", 1)),
            _seq(12, ("G4", 0.25), ("A4", 0.25), ("G4", 0.25), ("F4", 0.25),
                 ("E4", 0.5), ("D4", 0.5), ("E4", 0.5), ("F4", 0.5),
                 ("E4", 1)),
            _seq(16, ("D5", 0.25), ("C5", 0.25), ("Bb4", 0.25), ("A4", 0.25),
                 ("G4", 0.5), ("F4", 0.5), ("E4", 0.5), ("F4", 0.5),
                 ("D4", 1)),
            _seq(20, ("C5", 0.25), ("Bb4", 0.25), ("A4", 0.25), ("G4", 0.25),
                 ("F4", 0.5), ("E4", 0.5), ("D4", 0.5), ("C#4", 0.5),
                 ("D4", 1)),
            _seq(24, ("F4", 0.25), ("E4", 0.25), ("D4", 0.25), ("C4", 0.25),
                 ("Bb3", 0.5), ("C4", 0.5), ("D4", 0.5), ("E4", 0.5),
                 ("F4", 1)),
            _seq(28, ("G4", 0.25), ("A4", 0.25), ("Bb4", 0.25), ("A4", 0.25),
                 ("G4", 0.5), ("F4", 0.5), ("E4", 0.5), ("C#4", 0.5),
                 ("D4", 1)),
        ),
    ),
    BenchLine(
        name="slow-seven",
        description="G minor, 7/8, 68 bpm; long notes spread across a 2+2+3 bar",
        bpm=68.0,
        signature=(7, 8),
        tags=("7/8", "slow", "minor", "sparse"),
        notes=_notes(
            _seq(0, ("G4", 1), ("Bb4", 1), ("D5", 1.5)),
            _seq(3.5, ("C5", 1), ("Bb4", 1), ("A4", 1.5)),
            _seq(7, ("G4", 1), ("F4", 1), ("Eb4", 1.5)),
            _seq(10.5, ("D4", 1), ("F4", 1), ("G4", 1.5)),
            _seq(14, ("Bb4", 1), ("C5", 1), ("D5", 1.5)),
            _seq(17.5, ("Eb5", 1), ("D5", 1), ("Bb4", 1.5)),
            _seq(21, ("A4", 1), ("Bb4", 1), ("G4", 1.5)),
            _seq(24.5, ("F#4", 1), ("D4", 1), ("G4", 1.5)),
        ),
    ),
    BenchLine(
        name="waltz-fast",
        description="G major, 3/4, 156 bpm; lively waltz with eighths in the turn",
        bpm=156.0,
        signature=(3, 4),
        tags=("3/4", "fast", "major", "busy"),
        notes=_notes(
            _seq(0, ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5), ("D5", 1)),
            _seq(3, ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 0.5), ("A4", 1)),
            _seq(6, ("B4", 0.5), ("C5", 0.5), ("D5", 0.5), ("E5", 0.5), ("D5", 1)),
            _seq(9, ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("B4", 0.5), ("G4", 1)),
            _seq(12, ("D5", 0.5), ("E5", 0.5), ("D5", 0.5), ("B4", 0.5), ("C5", 1)),
            _seq(15, ("B4", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 1)),
            _seq(18, ("A4", 0.5), ("B4", 0.5), ("C5", 0.5), ("D5", 0.5), ("B4", 1)),
            _seq(21, ("A4", 0.5), ("F#4", 0.5), ("G4", 0.5), ("A4", 0.5), ("G4", 1)),
        ),
    ),
    BenchLine(
        name="sparse-modal",
        description="E Dorian, 4/4, 90 bpm; few notes, wide leaps, long tails",
        bpm=90.0,
        signature=(4, 4),
        tags=("modal", "sparse"),
        notes=_notes(
            _seq(0, ("E4", 2), ("F#4", 2)),
            _seq(4, ("B4", 3), (None, 1)),
            _seq(8, ("A4", 2), ("G4", 2)),
            _seq(12, ("F#4", 2), ("E4", 2)),
            _seq(16, ("B4", 2), ("C#5", 2)),
            _seq(20, ("B4", 2), ("A4", 2)),
            _seq(24, ("G4", 2), ("F#4", 2)),
            _seq(28, ("E4", 4)),
        ),
    ),
]


def main() -> int:
    print(f"{len(LINES)} lines")
    for line in LINES:
        tags = ", ".join(line.tags)
        print(f"{line.name:20} {line.bpm:5g} bpm {line.signature[0]}/{line.signature[1]} "
              f"{line.bars:2} bars  {line.description} [{tags}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
