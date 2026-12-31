"""The frequency space the band is sharing.

A part is written against what is already sounding: how far its notes sit from
everyone else's at that instant, and whether it is in a register nobody is
using. One shared Space, filled as parts are written, is the whole of "listen to
what the others are playing".
"""
from __future__ import annotations

from .fretboard import Note

# Bucket width in beats. A note is filed under every bucket it sounds through,
# so a lookup only looks at the buckets the window touches instead of scanning
# every note of every part. A sixteenth is fine enough that a long pad lands in
# a bounded number of buckets and coarse enough that a short note lands in one.
BUCKET = 0.25


class Space:
    def __init__(self) -> None:
        self.parts: dict[str, list[Note]] = {}
        self._buckets: dict[str, dict[int, list[Note]]] = {}
        # The same window is asked for repeatedly while a part is being written
        # (once per candidate pitch, then again in the last pass), so the answer
        # is kept until a part is added.
        self._cache: dict[tuple[float, float], tuple[tuple[str, int], ...]] = {}

    def add(self, name: str, notes: list[Note]) -> None:
        self._cache.clear()
        if notes:
            self.parts[name] = list(notes)
            buckets: dict[int, list[Note]] = {}
            for note in notes:
                first = int(note.start / BUCKET)
                last = int((note.start + note.dur) / BUCKET)
                for index in range(first, last + 1):
                    buckets.setdefault(index, []).append(note)
            self._buckets[name] = buckets

    def replace(self, name: str, notes: list[Note]) -> None:
        """Put a part in the space, or take it out when it has nothing left."""
        self._cache.clear()
        self.parts.pop(name, None)
        self._buckets.pop(name, None)
        self.add(name, notes)

    def line(self) -> list[Note]:
        """The sung line, under whichever name the path that filled this gave it."""
        for name in ("line", "source"):
            if name in self.parts:
                return self.parts[name]
        return []

    def names(self) -> list[str]:
        return sorted(self.parts)

    def sounding(self, start: float, dur: float) -> list[tuple[str, int]]:
        if not self._buckets:
            return []
        key = (start, dur)
        hit = self._cache.get(key)
        if hit is not None:
            return list(hit)
        first = int(start / BUCKET)
        last = int((start + dur) / BUCKET)
        out = []
        for name, buckets in self._buckets.items():
            seen = set()
            for index in range(first, last + 1):
                for note in buckets.get(index, ()):
                    if id(note) in seen:
                        continue
                    if note.start < start + dur and start < note.end:
                        seen.add(id(note))
                        out.append((name, note.pitch))
        self._cache[key] = tuple(out)
        return out

    def clearance(self, pitch: int, start: float, dur: float) -> int:
        """Semitones to the nearest sounding note of another part. 99 if free."""
        best = 99
        for _, other in self.sounding(start, dur):
            best = min(best, abs(other - pitch))
        return best

    def gaps(self, pitches: list[int], start: float, dur: float) -> list[int]:
        """Semitones from each pitch to the nearest sounding note, 99 if free.

        One look at the window for the whole set: asking `clearance` per pitch
        walked the same notes once per candidate.
        """
        others = [pitch for _, pitch in self.sounding(start, dur)]
        out = []
        for pitch in pitches:
            best = 99
            for other in others:
                distance = other - pitch
                if distance < 0:
                    distance = -distance
                if distance < best:
                    best = distance
                    if not best:
                        break
            out.append(best)
        return out

    def occupied(self, start: float, dur: float) -> list[int]:
        return [pitch for _, pitch in self.sounding(start, dur)]

    def choose(self, pitches: list[int], start: float, dur: float,
               centre: int | None = None, need: int = 2) -> int | None:
        """The pitch that sits clearest of the others, nearest the part's centre."""
        if not pitches:
            return None
        gaps = self.gaps(pitches, start, dur)

        def rank(pair: tuple[int, int]) -> tuple:
            pitch, gap = pair
            away = abs(pitch - centre) if centre is not None else 0
            return (gap < need, away, -gap, pitch)

        return sorted(zip(pitches, gaps, strict=False), key=rank)[0][0]

    def clash(self, pitch: int, start: float, dur: float, floor: int = 55) -> bool:
        """Is this note crowding something that is already sounding?"""
        if pitch < floor:
            return False
        return self.clearance(pitch, start, dur) <= 2
