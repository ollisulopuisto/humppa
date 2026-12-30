# humppa in five minutes

You play one line. humppa writes the rest of the band around it: bass, guitar,
keys, drums, and the parts it grew later (a string section, a rock organ). All
of it is rules, no model and no network, and every note is checked against what
the instrument can physically do and against what the other parts are playing.

## The shortest path, with no Live at all

```zsh
python3 -m humppa --demo --out band.mid --plan-md plan.md --tab bass.tab
```

Four things come out:

- `band.mid` — five tracks: your line, bass, guitar, keys, drums. Drag it into
  any DAW.
- `plan.md` — every decision the arranger made and the reason the rule had. Read
  this one; it is the difference between a black box and a bandmate.
- `bass.tab` — the bass part as fret numbers, so you can check it is playable.
- (with `--png band.png`) a piano roll, if matplotlib is installed.

`--demo` uses a built-in 16-bar line, so there is nothing to prepare. Your own
line goes in with `--in my-line.mid`.

## In Live

1. Install it: `docs/install-everything.md` has the steps (Live 12 Suite,
   AbletonOSC, Python 3.10+).
2. Drag **Humppa** from the browser's User Library onto a MIDI track. It is a
   MIDI effect, so it goes **before** the instrument.
3. Set the **source** track (the one with your line), the **role**, and the
   **target** track and slot.
4. Press **WRITE**. Role `band` writes four parts at once and needs four free
   tracks after the source; the other roles write one part.
5. If the status line is not telling you what to do, press **help**. It says the
   first thing that would stop a press: a missing folder, no interpreter found,
   or which field to fill. Then it says what WRITE will do.

## What to try, in order

1. **`band`** on a four-bar line: the whole band in one press.
2. **`harmony` + `strings`**: a cello, a viola and a violin that swell into the
   loud sections and stay clear of your line.
3. **`harmony` + `organ`**: chords on every eighth where the band is loud.
4. **`melody`** on a bassline: a counter line that answers the bass in the gaps.
5. Open `plan.md` (or the plan the terminal command prints) and disagree with
   one of its reasons. That reason is a rule in `humppa/styles.py`,
   `humppa/instruments.py` or `humppa/section.py`, and changing it is a one-line
   change plus a test.

## When something does not work

- **The status line is stuck or says nothing useful.** Press **help**. If it
  says there is no `humppa/` in the folder, the package is not unzipped where
  the device looks; if it says no python3, put an absolute path in the python
  field (Live has no shell PATH, and macOS's `/usr/bin/python3` is too old).
- **The device comes up empty or Live refuses it.** Make an empty Max MIDI
  Effect, open its editor, **File → Open** the matching `.maxpat` from
  `device/`, and save it as a device.
- **The engine says something in the terminal.** The same failures are easier to
  read there: `python3 -m humppa live --list` prints the set and what it found.

## What it will not do

It stays in key, in range, inside the instrument's physics and out of the other
parts' way, and it is weak at surprise: expect competent and a bit square. It
writes no melody when you give it a melody, it does not mix, and it has never
been loaded into a real Live session by the person who wrote it.
