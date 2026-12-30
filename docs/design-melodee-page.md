# Design: the humppa page in Melodee, on the MPC Sample

Status: proposal, plan only, no code. Written to be read before anything is
built, and to be argued with.

The question it answers: how does humppa's arrangement get onto an MPC Sample,
and what would it take to arrange from the device itself instead of from a
laptop.

## What exists, as code rather than as claims

**humppa (this repository, MIT).** 6,133 lines of standard-library Python, 340
tests, and on the default path no packages, no network and no model: `--png`
needs matplotlib for the piano roll, and the optional local model is off unless
it is asked for. `humppa/band.py` writes a whole band
around one played line in one call: `arrange_band(line, bpm, bar_len, bars,
tonic, mode, seed, swing, humanise, drum_map)` takes a list of notes and gives
back a bass, a guitar, a keys part and drums, each checked against the others.
A 16-bar band takes 13 ms on a desktop (README, "Speed"). Three ways in today:
the Max for Live device, the terminal, and files.

**Melodee (Kerem Kiliç, Ellic Studio, AGPL-3.0-only).** A 16-track groovebox
that runs on the MPC Sample in place of the stock app, started from the
microSD card. C++ on JUCE, over the sample-base runtime. Its engine, model and
file formats are the `ellic-core` submodule (MIT), shared with melodee-move and
carrying a "no UI, no hardware" rule; its screens, pages and the MPC shell are
`src/melodee/` in Melodee's repository. Firmware 1.3.0.12, 1.4.0.7 and 1.4.0.8
only. On 1.4 it needs **Developer Mode** on, and asks at each boot whether to
run the card's autorun script. Nothing on the MPC itself changes: delete
`autorun` and `autorun.sh` and the stock app is back.

**Melodee's extension points, as they actually exist:**

- Plug-ins: VST3, LV2, CLAP, VST2 and Open MPC, from `Melodee/Plugins`.
- Schwung modules: sound generators, audio effects and MIDI effects, a plug-in
  kind of their own (`plugin/plugin_kinds.h`, `schwung/`). A module can draw
  its own screen through `schwung/host.js`.
- The web page on `melodee.local`: files, plug-in install, modules, the manual.
- MIDI files both ways. Out: `Melodee/MIDI/<name>.mid`, format 1 at 960 ticks
  a quarter. In: "a `.mid` in the browser loads with Push: every note onto the
  selected track's clip playing, as many bars as they take (128 at most), one
  undo" (docs/MELODEE.md, "Print and freeze").

There is no documented way for a third party to add a page. Every page is
compiled into `src/melodee/pages/` and registered with `PageId`.

**The Python Melodee can run.** A Schwung module may bring its own Python, and
only for a module whose id is in `needs_python()`
(`src/melodee/schwung/python.cpp`). Today that list is `{"webstream"}`, one
entry, hardcoded. What arrives for it: python-build-standalone 3.13.18 for
aarch64, install_only_stripped, fetched with the module archive by the
manager, trimmed and precompiled into the module's folder, 42,959,609 bytes on
the card (`python_on_card`) and up to 160 MB of RAM while it is prepared
(`python_in_ram`). The card is noexec, so the program runs from RAM. None of
this is in Melodee's own build or release.

## The seams

Four are real. The first three are about where the engine runs; the fourth is
about who owns the page.

### (a) A page in a fork, engine ported to C++

The fork adds `pages/humppa_page.cpp`, and humppa's rules become C++ inside
`ellic-core` or the fork's own module.

- Good: one artifact. No Python on the card, no 43 MB, no 160 MB, no process
  boundary, no startup wait. It obeys the render thread's rules by
  construction, and it ships with the app's own update path.
- Bad, and it is the decisive one: 6,133 lines of rules would be rewritten,
  and the value is in the rules and in the 340 tests that pin them, not in the
  syntax they are written in. A port is a second implementation that has to be
  kept equal to the first by hand, or the Python one dies. Two engines that
  drift is worse than one engine that is slow.

### (b) A page in a fork, engine kept as Python, run from the card

The fork's page starts `bin/python3` from a folder on the card, the way the
module Python already works, and talks to it over a pipe or a socket.

- Good: the engine that runs on the MPC is the engine that is tested, byte for
  byte, the same one the Live device drives. Nothing is ported, so nothing can
  drift.
- Bad: 43 MB of card and up to 160 MB of RAM for the interpreter, measured by
  Melodee for a different program, before a single note is arranged. Bad: a
  fork has to add its own id to `needs_python()` or grow its own copy of the
  manager's fetch-and-trim step, because the mechanism is not open to modules
  it does not know. Bad: a process boundary on a device that is playing audio,
  with the interpreter starting while the transport runs.

### (c) No Melodee code at all: the file seam

humppa writes the arrangement to one `.mid`, a three-line snippet splits it into
one file per part, the card carries them, and Melodee imports them one track at
a time.

- Good: it works today, with no fork, no license question and no code. It is
  the only option that can be tried this week.
- Bad: four manual imports for a four-part band, and a `.mid` import puts every
  note of the file onto one track, so the files have to be split by part
  before they leave the computer. It answers "does this arrangement belong on
  the device", not "can the device arrange".

### (d) Upstream: the page as a Melodee feature

The page lands in Melodee itself, and the fork question goes away.

- Good: it would be maintained by the person who maintains the app, and it
  would ship in the release zip, which is the only channel that updates on the
  card at all.
- Bad: it makes humppa's engine part of an AGPL product by someone else's
  decision, and it depends on an author who has not been asked and who owes
  nothing. It also means the page's shape is his to choose.

## Recommendation

Try (c) first, because it costs nothing and answers the question that decides
the rest: whether a humppa arrangement is worth having on the device at all.

If it is, build (b), because the engine that exists is the engine that is
tested, and a port would quietly become a second product. Take (a) only if (b)
fails in practice on RAM or on startup time, and take (d) only if the author
says yes to it.

Whatever is built, the boundary is the same: the engine stays in humppa, under
MIT, behind an interface that takes notes and gives back notes. The page lives
in the fork, under AGPL. No Melodee source comes into this repository.

## The page, on the MPC's controls

Melodee's page grammar is fixed and worth obeying: B1 is back or cancel, B3 the
verb, K1 to K3 are the three cards above them, the pads are the page's job, and
there are no sentences on screen (docs/MELODEE.md, "Across every page"). A page
that invents its own grammar will look like a bug.

What the page does: it reads the selected track's clip, arranges a band around
it, and writes the four parts to free tracks.

**Reading.** The clip's notes, reduced to a line the way the device path
already reduces them: the top note of each onset, each cut at the next onset
(`arrange.melody_of`). The project's tempo, time signature and key are the
arrangement's tempo, metre and key, which is the same rule the Live device
follows: the set's scale is the key, humppa stays inside it and breaks out only
on purpose.

**Writing.** Parts go to tracks with no engine and no clips, never over
something that exists. Clips are named after what produced them, the way the
Live device names its clips. If there are not four free tracks, the page says
so and writes nothing: half a band is worse than none, because the other half
is in the way.

**The controls.** One honest mapping, to be argued with:

| Control | Job | With Shift |
| --- | --- | --- |
| Pads 1 to 4 | The four parts, lit when they will be written; a tap leaves one out | Solo one part |
| Pads 5 to 8 | The sections, in the track's colours; a tap turns a section loud or quiet | Cycle its fill |
| Pads 9 to 16 | The parts' bars in view, a meter of what will be written | |
| K1 | STYLE | Its variant |
| K2 | DENSITY | SWING |
| K3 | HUMANISE | SEED (turn to reroll) |
| B1 | BACK | |
| B3 | WRITE (arrange, then write the lit parts) | Write to the playing clip's track instead, asked first |
| Wheel | The bar in view | Fine edit |
| Push | The same as B3 | |
| − / + | The clip, when more than one is in hand | Undo |

The screen shows what the cards cannot: the four parts as four lanes with
their note counts, the key and the sections, and one line of words only in the
ask sheet that warns before writing over anything.

## The AGPL and MIT boundary

- humppa is MIT. Melodee is AGPL-3.0-only. `ellic-core` (engine, model, file
  formats) is MIT. `sample-base` (the runtime starter) is AGPL-3.0.
- MIT code can go into an AGPL work. The combination is then AGPL, and its
  source has to be offered to whoever gets the build. So a fork that bundles
  humppa's Python, or a port of it, is an AGPL product as distributed, and
  humppa's part inside that build carries the fork's AGPL obligations. humppa's
  own repository is unaffected: it stays MIT for everyone using it in Live.
- The other direction is forbidden: AGPL code cannot come into this MIT
  repository. So the page, the shell code and anything from `src/melodee/`
  stay in the fork, and the interface between the two is notes in, notes out.
- If the engine runs as a separate program the fork starts, there is an
  argument that the two are separate works. Do not rely on it. Publishing the
  fork's source costs nothing and removes the question.
- Credit is not optional. Melodee's `AGENTS.md` asks any fork to keep the
  copyright and SPDX headers, to keep Kerem Kiliç and Ellic Studio in the
  README, the About text and the release notes, and to name Melodee as the
  origin wherever the fork says where it comes from. The boot animation's logo
  and backdrop are not AGPL and must be replaced before a public release of a
  fork (`tools/boot_art.py`).

## The bundled Python, verified from the source

What a module gets, and what it cannot get, read from
`src/melodee/schwung/python.h` and `python.cpp`:

- `bool needs_python(const std::string& id)` loops over `{"webstream"}`. One
  id, in the app's source. A module whose id is not there gets no Python.
- `PythonRelease python_release()` pins cpython 3.13.18, python-build-standalone
  20261215, aarch64-unknown-linux-gnu, install_only_stripped, by sha256 and
  size, and the manager fetches it with the module's archive.
- `python_on_card = 42,959,609` bytes: `bin/python3`, `lib/python313.zip`
  without tkinter, idlelib, the tests, ensurepip, pip and turtledemo, the 60
  shared objects of `lib-dynload`, and a stamp.
- `python_in_ram = 160 MB`, checked against `fits_in_memory()` before anything
  is written.
- `has_python(folder)` is a stamp match plus `bin/python3` and
  `lib/python313.zip` being there.
- The card is noexec, so the interpreter and its programs run from RAM.

The consequence for this design: "humppa as a Schwung module" is not a shape
that exists. A Schwung module is a synth, an audio effect or a MIDI effect;
humppa is none of those, and the Python that comes with one is granted by the
app's own list, not by the module asking for it. The module Python is a
precedent to copy inside a fork, not a door that is open.

## The trial, with no code

1. Check the MPC's firmware is 1.3.0.12, 1.4.0.7 or 1.4.0.8. On anything else
   Melodee does not start, and there is nothing to trial.
2. Back up the card, and move any existing `autorun` folder aside. Melodee's
   `autorun` replaces it.
3. Install Melodee from its release zip, per its quickstart. On 1.4, turn
   Developer Mode on first (stock app, Settings, DEV ENHANCEMENTS (BETA)).
4. On the computer, arrange one clip with humppa and split the result into one
   file per part. The demo writes a single file with five tracks, the sung line
   and the four parts; the trial needs four files, one for each part, because an
   import puts every note of a file onto one track. The line stays where it
   already is. The split is three lines against humppa's own MIDI reader and
   writer:

   ```
   python3 -m humppa --demo --out band.mid
   python3 -c "from humppa import smf; m = smf.read('band.mid')
   for t in m.tracks[1:]:
       smf.write(t.name.lower() + '.mid', smf.MidiFile(ppq=m.ppq, tempo=m.tempo, tracks=[t]))"
   ```
5. Copy them to the card, into a folder the browser shows.
6. In Melodee, pick a free track and import each file with Push. Four imports,
   four tracks.
7. Play it, and answer three questions in writing: is the arrangement worth
   having on the device, does it survive the MPC's own sounds, and how long did
   the four imports take.

What the trial cannot answer: whether the device can arrange, and whether a
page is pleasant to use on a 16-pad screen. Those need (b) or (a).

## What to ask the author, when the user decides to ask

Not now, and not by an agent. The questions, in the order they matter:

1. Is a third-party page in Melodee something he wants at all, or is a fork the
   only accepted way?
2. If he wants it, is there an extension point he would prefer: a plug-in kind,
   or a Schwung module kind that is a tool rather than a sound?
3. What would he require of a fork beyond the credit rules already written in
   `AGENTS.md`?
4. Could the page come upstream, and under which licence, given that humppa's
   engine is MIT and his app is AGPL?

## Firmware and Developer Mode risks

- Three firmwares, named in the quickstart and the site. On any other, Melodee
  does not start and the stock app keeps running: the failure is a device that
  boots as Akai sold it, not a brick.
- On 1.4 the app needs Developer Mode, a beta page in the stock settings, and
  asks at each boot whether to run the card's autorun script. A firmware update
  can turn Developer Mode off again and can break the app outright.
- A fork has no update channel. Installed Melodee only accepts an update zip
  signed with the release key in `shell/update.h`, so a fork's build is
  installed by hand, every time, over the card.
- The card's autorun is a single slot. Melodee's install replaces an existing
  one, and its updater refuses a card whose `autorun.sh` starts something else.
- Melodee takes port 80 from the stock web server while it runs and gives it
  back when it stops, a crash included. A fork inherits that behaviour.
- The device's own projects, samples and expansions are readable from Melodee;
  nothing here writes into them, and the plan does not change that.

## What this plan does not know

- Whether the MPC Sample has the RAM to hold a Python at all while it plays.
  The 160 MB is Melodee's own measurement for preparing an interpreter, not for
  running an arrangement under the transport.
- How fast a band is arranged on an ARM CPU of that class. The 13 ms in the
  README is a desktop measurement, and the bench has never been run on the
  device.
- Whether four clips can be written from a page while the transport runs
  without a glitch. Roll reads and writes clip notes; a batch of four new clips
  on four tracks is a different thing and is untested.
- Whether the user wants the page after hearing the trial. That is the answer
  the rest of this document waits on.
