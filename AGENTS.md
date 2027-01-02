# Notes for anyone (or anything) working on this

## What this is

One played line in, a band around it out. Rules only: no model in the arranging
path, no network, no dependencies outside the Python standard library.

`ROADMAP.md` is where it is going; `TODO.md` is what to do next, known bugs
included.

## Before you change anything

```
python3 -m unittest discover -s tests     # the whole suite, about a minute
ruff check . && npx eslint@10.17.0 device  # what CI lints with
python3 bench/bench.py                    # where the time goes
```

Read `.jules/bolt.md` first if you are here to make it faster: it records what
was already tried, what was kept and what was reverted, and why.

## Rules that matter more than speed

- **The music must not change by accident.** If a change is meant to be a pure
  speedup, prove it: the demo must still render byte-identical MIDI, and a
  randomized comparison against the old code should show zero differences. Every
  entry in `.jules/bolt.md` says how it was checked.
- **Measure before and after, same machine, same process order, several runs,
  median.** A single run on a shared machine means nothing. Keep a change only
  when the win is bigger than the run-to-run spread.
- **The device has never been loaded in a real Live or Max session.** Do not
  write documentation that says otherwise. The `.amxd` is built by
  `device/make_device.py` from the `.maxpat`, and `python3 device/make_device.py`
  verifies it round-trips, which is not the same as Live opening it.
- **Physics numbers are estimates, not measurements.** They are plain data in
  `humppa/instruments.py`; if one feels wrong for a real instrument, say so
  rather than quietly tuning a part around it.
- **Third-party code stays attributed.** Material adapted from MIT-licensed
  projects is marked where it is used and reproduced in
  `THIRD_PARTY_NOTICES.md`. Do not paste in code from a project without a
  licence.

## Layout

The package is one module per idea; `README.md` has the full map. In short:
`fretboard` knows notes and the hand, `harmony` finds key and chords, `parts`
writes each role, `physics` enforces what an instrument can do, `space` is what
the band already sounds like, `arrange` is the one entry point everything else
calls.

## The band path

`humppa/band.py` writes all four band parts in one call: the bass, the guitar,
the keys above the sung line, and the drums, each checked against the ones
before it. The device's `band` role and the tests both go through it, and
`tests/test_band.py` holds it to the shipped `demo/band.mid`: same notes,
whichever way in. If you change a writer, expect that test to tell you.

## Tests

They put the repository root on the path themselves, so there is nothing to
install. `tests/fake_live.py` is a small AbletonOSC to test against; the device
test uses the real ports 11000/11001 and skips itself if something is already
listening there (for example a running Live).
