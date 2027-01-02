# TODO

The next things to do, in order. The why is in `ROADMAP.md`. Last checked against
the code on 2027-01-02.

## Now: get back to green

The working tree has uncommitted exploration work. As it stands it fails the
suite and the linter.

- [x] **`cli.arrange` breaks callers without the new flags.** `args.explore` and
      `args.radiohead` are read directly, so the namespaces built in
      `tests/test_decisions.py` and `tests/test_render.py` raise
      `AttributeError`. Read them with a default, or add them to the tests.
- [x] **Lint `humppa/explore.py`**: unused import, unused variables, import order
      and en dashes. `ruff check .` lists them.
- [x] **`tests/test_explore.py`**: each pool's chords, level order, unknown level
      falls back to diatonic, and explore off changes nothing.
- [x] Prove the default path is untouched: demo MIDI byte-identical to `main`.
- [x] Commit it.

## Now: bugs in what is already there

- [x] **Half the takes lose parts in Live.** `with strings`, `full band`,
      `ballad` and `radiohead` write strings or percussion, but
      `humppa/live_cli.py` only sends the roles in `band.BAND`. The report does
      not mention it. Write the extra parts, and say how many tracks are needed.
- [x] **`humppa song` loses them too.** Same loop in `humppa/song_cli.py`: the
      demo's last chorus casts strings and a shaker, and `song.mid` has neither.
      `humppa takes` does it right; share its code.
- [x] **A song in C is labelled as A.** `tonic=home_tonic or 9` in
      `humppa/song.py` treats C (0) as missing. Test with `is None`. The
      `tonic=... else None` in the same function has the same flaw.
- [x] **`humppa song --in` ignores the file's tempo and metre** and always uses
      96 bpm and 4/4. `smf.read` already returns both.
- [x] **Takes count from 1 in `live` and from 0 in `song`**, and the `song` help
      says 0-6 when there are eight. Count from 1 everywhere.

## Next: explore that you can hear

- [x] On the demo line `mild` and `adventurous` give identical chords. Let the
      level change the scoring, not only the pool.
- [x] `augmented_sixth_pool` adds the same chord three times. Give Italian,
      French and German their own voicings, or call it one chord.
- [x] `--explore` exists on the file command and in `arrange_song`. Add it to
      `song` and `live`, then to the device menu.
- [x] One helper for merging pools; `cli.py`, `song.py` and `explore.py` each have
      their own copy.

## Next: first real Live session

Needs a person with Live 12 Suite. Write the exact versions down.

- [ ] `Humppa.amxd` opens; the panel is laid out as intended.
- [ ] `HumppaEverything.amxd`, the same.
- [ ] Node for Max finds `band.js`, `panel.js`, `cli.js` and a Python.
- [ ] Refresh lists the tracks. WRITE, role `band`, makes four clips. Launch plays.
- [ ] Undo after WRITE: how many presses does it take?
- [ ] Save, close and reopen the Set: what survives?
- [ ] Time WRITE to clips: Python, AbletonOSC and Live separately.
- [ ] Notes go in `docs/live-session-log.md`; each surprise becomes a test where
      the fake can reproduce it. Then update "never loaded" in `README.md` and
      `AGENTS.md`, for exactly what was seen.

## Next: three spikes

Each is small, throwaway, and ends with a yes or a no in `docs/spikes/`.

- [ ] **Extension.** Right-click a clip, run `python3 -m humppa`, write one part
      back. Then: can it create tracks and scenes, is it one undo, may we
      redistribute it? Needs a Suite beta.
- [ ] **LOM write.** Replace AbletonOSC for one WRITE from the device: clip,
      notes, name. Look for a way to group the undo.
- [ ] **MIDI Tool.** One bass part from a hand-ported JavaScript rule. Is the
      preview instant, and how much code would a whole role be?
- [ ] On a Push 3, if one can be borrowed: does a device with `node.script` run
      standalone?
- [ ] Repeat the results on Live 13 when it is out.

## Then: the listening bench

Before any new musical feature, so there is something to judge it with.

- [x] Twenty lines we may redistribute: slow, fast, 3/4, 7/8, major, minor,
      modal, sparse, busy, a bassline, a riff.
- [x] `bench/listen.py`: render every line with two versions, shuffled, with a
      page that plays A and B and records the choice.
- [x] Squareness numbers per render: repetition, syncopation, density and
      register contour, distinct fills.
- [x] Record a baseline from `main`.
- [ ] First things to try against it: stops and unison hits, hook quoting, bass
      slides.
- [x] Write many and keep the best: `humppa takes` scores all eight takes.
- [ ] Fifty candidates need writers that vary: today the seed moves only the bass,
      and only on 2 of the 20 bench lines.
- [ ] The string section writes notes its own players cannot reach: over the bench,
      50 hand positions off the board and 6 jumps that are too fast. The band used
      to drop those reports; `humppa takes` now counts them.

## Docs

- [x] The README's test table covers only part of `tests/`. Complete it or
      replace it with a description of the groups.
- [ ] One example per kind of song, with the command that makes it.

## Housekeeping

- [ ] The suite's time is nearly all in the files that use AbletonOSC's fixed
      ports. The rest finishes in seconds. Document running them apart.
