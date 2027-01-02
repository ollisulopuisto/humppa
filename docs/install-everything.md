# The everything device: humppa, the ableton tools and imagine-music

One Max for Live device that runs three engines, each of which stays a program of
its own. Nothing of the other two is copied into this folder: the device builds
one command per press and runs it in that repository's own folder.

This is the install note for the everything device, kept in the repository so it
moves with the device it describes.
The other two engines are your own repositories; section 4 says where they go.

**Nothing here has ever been opened in a real Live or Max session.** The first
press is the test.

## What you need first

- **Ableton Live 12 Suite.** Both devices are Max MIDI effects and they drive
  their Node scripts through Node for Max, which ships with Suite.
- **AbletonOSC.** All three engines write into Live through it, not through the
  device. Without it they report that Live is not answering.
- **Python 3.10 or newer** for humppa (it uses `zip(strict=...)`, which 3.9 does
  not have), and **uv** for the other two, which manage their own environments.
- **A Gemini API key** for `imagine: generate`, in that project's own `.env`.
  Nothing else needs the network.

## 1. humppa, where the device looks for it

```zsh
mkdir -p ~/Music/Ableton/"User Library"/humppa
cd ~/Downloads
unzip -o humppa-everything.zip -d /tmp/humppa-everything
cp -R /tmp/humppa-everything/*/. ~/Music/Ableton/"User Library"/humppa/
ls ~/Music/Ableton/"User Library"/humppa/humppa/__main__.py
```

## 2. The devices (self-contained `.amxd` bundles)

Each `.amxd` bundles its Node scripts directly inside the container
(`band.js`, `panel.js` and `cli.js` in `Humppa.amxd`; `everything.js`,
`panel.js` and `cli.js` in `HumppaEverything.amxd`), so Live unpacks them
alongside the patcher with no separate `.js` files to keep next to it. Copy the
devices into the User Library, or drag them straight from `humppa/device`:

```zsh
cd ~/Music/Ableton/"User Library"/humppa/device
cp Humppa.amxd HumppaEverything.amxd ~/Music/Ableton/"User Library"/
ls ~/Music/Ableton/"User Library"/Humppa*.amxd
```

## 3. A Python humppa can run

```zsh
uv python install 3.12
uv python find 3.12
```

That prints an absolute path. The devices automatically search uv-managed
Pythons under `~/.local/share/uv/python`, Homebrew, and system Pythons. To pin
a specific Python, `uv`, or repository path without editing the device, create
`~/.humppa/device.json` with any of the keys `humppa`, `ableton`, `imagine`,
`python`, or `uv`.

## 4. The other two engines

Your private `ableton` repo and the public `midi-thinker`. The device starts with
these two folder fields **empty**, on purpose: a public repository should not
name where your repositories live. Put them here and enter the same two paths in
the panel, once per set:

```zsh
mkdir -p ~/Documents/koodi && cd ~/Documents/koodi
gh repo clone ollisulopuisto/ableton ableton        # private, needs your gh auth
git clone https://github.com/ollisulopuisto/midi-thinker midi-thinker
```

Each manages its own environment with uv, which prepares it on the first run:

```zsh
cd ~/Documents/koodi/ableton && uv sync
cd ~/Documents/koodi/midi-thinker && uv sync
```

For `imagine: generate`, put your Gemini key in `~/Documents/koodi/midi-thinker/.env`
as that project's README describes. Without it, that one tool fails and the other
seven do not care.

## 5. AbletonOSC, as a control surface

```zsh
mkdir -p ~/Music/Ableton/"User Library"/"Remote Scripts"
git clone https://github.com/ideoforms/AbletonOSC ~/Music/Ableton/"User Library"/"Remote Scripts"/AbletonOSC
```

Then in Live: **Settings → Link, Tempo & MIDI → Control Surface → AbletonOSC**,
Input and Output at None, and restart Live.

## 6. Prove each engine without the device

```zsh
cd ~/Music/Ableton/"User Library"/humppa
"$(uv python find 3.12)" -m humppa live --list          # humppa: the tracks in the set

cd ~/Documents/koodi/ableton
uv run ableton_ui.py --list-presets                     # the ableton tools: 19 progressions

cd ~/Documents/koodi/midi-thinker
uv run imagine-music.py --generate                      # imagine-music, from song_data.py
```

If one of those fails, the device would fail the same way, and it is easier to
read here.

## 7. The device

**User Library → HumppaEverything**, dragged onto a MIDI track before the
instrument. Every control is a dropdown menu or toggle (no typing fields):

| menu | what it is |
| --- | --- |
| `tool` | which engine and which of its jobs |
| `source` | the track with your line (populated from Live on refresh) |
| `target`, `slot` | where the result goes (populated from Live, with `(new track)` appended; slots 1–16) |
| `key`, `scale`, `progression` | for the chord tools (`auto` lets the tool decide or match the set) |
| `clips` | for `ableton: harmonize`: preset clip pairs like `1:1,2:2`, or `auto` for `source:1,target:slot` |
| `time-signature`, `style` | for the drums tool (`7/8`, `prog_metal_7_8`, etc.) |

Engine folders and `python`/`uv` binaries are resolved automatically from
`~/Music/Ableton/User Library/{humppa,ableton,midi-thinker}`, uv/Homebrew/system
locations, or optional overrides in `~/.humppa/device.json`. `ableton` and
`imagine` never default to personal checkout paths, and a press tells you if a
folder is missing.

WRITE runs the chosen tool and puts the last lines of its answer in the status
line. A press that cannot run says why instead of guessing: a missing folder, or
a field whose value starts with `-` (which the tool would read as an option).

## What to try first

1. **humppa: band** with four free tracks after your line: bass, guitar, keys,
   drums in one press.
2. **ableton: chords**, key `Bb`, scale `major`, progression `I IV V vi`, into a
   free slot: the chord progression lands as a clip.
3. **ableton: drums**, time signature `7/8`, style `prog_metal_7_8`: four
   variations down the track.
4. **humppa: strings** and **humppa: organ** on the same line, to hear the two
   newest parts.
5. **imagine: generate** last, because it needs the key: it writes a `.mid` file
   in its own folder rather than a clip.

## What is likely to break, and what to do

- **Either device may not open.** `make_device.py` builds the `.amxd` from the
  `.maxpat` and verifies the container round-trips, which is not the same as
  Live opening it. Fallback: make an empty Max MIDI Effect, open its editor,
  **File → Open** the matching `.maxpat`, and save it as a device.
- **The panel may look wrong.** Neither presentation layout has been seen by a
  human, only generated.
- **`uv: command not found`-style failures.** Live launches without a shell
  PATH; put the absolute path in the `uv` field (`which uv`).
- **The ableton tools refuse an occupied slot** unless they are told to
  overwrite, and they take tempo, time signature and key from the open set by
  default, so their clips match what is playing.
- **`imagine: generate` writes a file, not a clip.** It does not go through
  AbletonOSC at all; the status line gives you the path.
- **The counterpoint tool is not in the menu.** Its repository exposes it as an
  interactive screen, not a command, so there is nothing for the device to run;
  use it from the terminal in that repo.
- **Two presses at once.** A second press waits for the first, because only one
  helper can own AbletonOSC's reply port.

## What is not in this folder

- **The `ableton` repository.** It is private, so no copy of it is bundled here;
  section 4 clones it into your own machine. Nothing of its code is in humppa's
  repository either: the device only runs its command.
- **`midi-thinker`.** Public, but the same rule applies: its own repository,
  its own environment, its own key.
- **Anything Melodee.** `docs/design-melodee-page.md` in this folder is a plan
  for the MPC Sample. No code.
