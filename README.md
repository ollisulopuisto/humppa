# humppa

Play one line. It harmonises it and writes another part around it: bass, rhythm
guitar, harmony, melody or drums. Every note is checked against what the
instrument can actually do, and against what is already playing.

Rules only. No model, no network, nothing to install beyond Python. The one
exception is the piano roll picture: `--png` needs matplotlib, and everything
else works without it.

Three ways in: a Max for Live device inside Live, a terminal command over OSC,
or plain MIDI files. New here: `docs/quick-start.md` is the five-minute path,
and the device carries the same steps on its panel.

The name is from the Finnish dance band music: it plays the rest of the band
around your line.

Status: works, tested, and never yet loaded into a real Live or Max session. The
sections at the end say exactly what has been run and what has not.

## In Ableton, as a device

`device/Humppa.amxd` is a Max MIDI effect. Drop it on any MIDI track, pick
the source track, the role and the instrument, press WRITE, and the new part
lands in a clip slot on the track you named.

Install, once:

1. Unzip this package to `~/Music/Ableton/User Library/humppa`, so that
   folder holds `humppa/`.
2. Copy `device/Humppa.amxd` into `~/Music/Ableton/User Library/` (it bundles
   `band.js`, `panel.js` and `cli.js` inside the `.amxd` container).
3. In Live, open the browser's User Library and drag **Humppa** onto a
   MIDI track. It is a MIDI effect, so it goes before the instrument.
4. The device reads the set on load: both track menus fill with your track
   names (with `(new track)` appended to target) and the log shows tempo and
   track count, newest line on top. Press **refresh** after adding tracks.
   **launch** plays what WRITE writes as soon as it is there.

Controls (all dropdown menus or toggles — no typing fields): source track,
role, instrument, style, feel, explore, target track, first slot (the next free
one is used if it is taken), and launch. Repo and Python paths are resolved
automatically (with optional overrides in `~/.humppa/device.json`). WRITE
reports how many notes it wrote, how many fingering problems it found and how
many clashes with the source track, or the error.

**Role `band` writes the whole band in one press.** It arranges the bass, the
guitar, the keys and the drums, and puts them on the four tracks starting at the
target track, one clip each in the slot you picked, so a scene holds one band.
Instrument and style are ignored in band mode: each part gets its own. All the
slots are checked before anything is written, so a taken slot means nothing is
written at all rather than half a band. The set needs four free tracks after the
source; the device says so if it does not have them.

The device is a front panel: the arranging is the Python package below, run as a
child process, and it writes into Live through AbletonOSC. Node for Max ships
with Live 12 Suite; nothing else to install.

If the device does not open, the same panel is in `device/Humppa.maxpat`:
make an empty Max MIDI Effect in Live, open its editor, File > Open the
`.maxpat`, and save the device.

### The everything device

`device/HumppaEverything.amxd` is the same idea as a panel over three engines,
because the three are separate programs rather than libraries to merge: humppa
here, the ableton tools (chords, drums, harmonize, reharmonize) in their own
repository, and imagine-music (Gemini plus pretty_midi) in its own. The panel
arranges and generates nothing itself: it collects the choices, runs one tool's
own command, and reports what came back in the status line.

| tool | what it runs | where |
| --- | --- | --- |
| `humppa: band`, `humppa: strings`, `humppa: organ` | `python3 -m humppa live ...` | the humppa folder |
| `ableton: chords`, `drums`, `harmonize`, `reharmonize` | `uv run ableton_ui.py ... --to-live` | the ableton tools folder |
| `imagine: generate` | `uv run imagine-music.py --generate` | the imagine-music folder |

Nothing of the other two repositories is bundled with this one: the panel calls
their commands, so their dependencies stay theirs. All panel controls are
dropdown menus or toggles (no typing fields). Folders and `python`/`uv` are
resolved automatically from `~/Music/Ableton/User Library/` or optional
overrides in `~/.humppa/device.json` — the ableton and imagine folders never
guess personal checkout paths, and a press says which one is missing.
`ableton: harmonize` reads the `clips` menu (presets like `1:1,2:1`, or `auto`
for `source:1,target:slot`) and not the progression menu. `imagine: generate`
needs that
project's model key and writes a file rather than a clip, and the ableton tools
need their own `uv sync` the first time. `device/make_device.py` builds both
devices from their descriptions and verifies both containers.

## In Ableton, from a terminal

It talks to [AbletonOSC](https://github.com/ideoforms/AbletonOSC), a remote
script for Live that answers on UDP 11000 and listens on 11001. Install it in
Live's MIDI Remote Scripts folder and set it as a Control Surface (Settings,
Link Tempo & MIDI); nothing else is needed, and the package speaks its protocol
directly rather than wrapping it.

```
# what is in the set right now
python3 -m humppa live --list

# read track 1, write a bass part into the first empty slot of track 2
python3 -m humppa live --role bass --from-track 1 --to-track 2
```

`--from-track` defaults to the first track that has notes, `--to-track` to the
next track after it, `--slot` to 1. Track and slot numbers are the 1-based ones
you read off the Live window; the OSC layer converts.

An occupied slot is refused rather than layered over, because Live ignores
`create_clip` on a slot that already holds a clip and then happily accepts the
notes on top of the old ones. `--overwrite` deletes the clip first, `--next-slot`
takes the next free one, and a scene is added when the track is full.

**A second press is a second take.** With `--next-slot`, which the device always
uses, each new slot plays the line another way and the clip is named after it. A
band goes round eight takes, `straight`, `strut`, `laid back`, `full tilt`,
`with strings`, `full band`, `ballad` and `radiohead`; a single part goes through
its instrument's own styles unless `--style` names one.
Set the first slot below the takes you have to start again from the first, or
ask for one with `--take`.

To hear them side by side without Live, `python3 -m humppa takes --in
line.mid` (or `--demo`) writes one MIDI file each into `takes/`.

The last four takes add strings, and `full band` a shaker. Those extra parts are
in the files `takes` writes; `live` writes only the bass, guitar, keys and drums.

Clips loop, so a part written into Live turns round: the bass approaches the
first chord again and the kit fills into the top, in a loop of four bars or
more. A MIDI file still ends where it ends.

One clip is the line: the one playing on the source track, or the first with
notes if nothing is. `--from-slot` names another.

Roles: `bass`, `rhythm`, `harmony`, `melody`, `drums`, or `band` for all four
band parts in one go (bass, guitar, keys, drums, each on its own track starting
at `--to-track`). Styles: `--style`, one
of `heavy`, `sparse`, `stabs`, `strummed`, `picked`, `driving`, `walking`, `rock`,
`halftime`, `busy`, `shaker`, `tambourine`, `comp`, `broken`, `pad`, `stab`,
`swell`, `line`. A style the chosen instrument does not have falls back to its
first, and the report says which one was used.

Roles and what they write:

| role | instrument | what it plays |
| --- | --- | --- |
| `bass` | electric bass | root on the downbeat, fifth, approach note into the next bar, a flourish over the held root |
| `rhythm` | electric guitar | power chords, low in the verse and up an octave in the chorus |
| `harmony` | keys, pad | voiced chords, lifting or dropping out rather than crowding the line |
| `melody` | lead synth | a counter-line in the holes the sung line leaves |
| `drums` | drum kit | straight rock groove with a fill at the end of each section |

`--instrument` picks one of `electric-guitar`, `acoustic-guitar`,
`electric-bass`, `drum-kit`, `percussion`, `piano`, `electric-piano`, `organ`,
`strings`, `brass`, which sets the register, the polyphony and the physics the
part is written inside. Left out, the role's default is used. `--dry-run`
arranges and reports without writing. `--fire` launches the new clip.

## As files

```
python3 -m humppa --demo --out band.mid --png band.png --plan-md plan.md --tab bass.tab
python3 -m humppa --in my-line.mid --out band.mid --print-tab
```

Five tracks in one MIDI file, GM programs set, a chord marker on every bar.
`--demo` uses a built-in 16-bar A minor line so it runs with no input.

`--explore mild|adventurous|wild` widens the chords it may choose from, and
`--radiohead` adds chords that float rather than land.

A whole song, section by section, each with its own take:

```
python3 -m humppa song --demo --out song.mid
python3 -m humppa song --in my-line.mid --section-bars 8 --out song.mid
```

The demo changes key and instruments between sections. Your own line is cut into
equal sections, and is written at 96 bpm in 4/4 whatever the file says. The song
file holds the four core parts, not the strings or percussion a take may add.

## Who decides what

All of it is rules, so the split is: the code owns physics, and the taste is a
small set of arrangement rules you can read and change.

- key and chords come from the line (Krumhansl key detection, then chord scoring
  per bar against the melody notes, with root motion by fourth or fifth rewarded)
- sections are four-bar blocks with an energy per block
- each section names one rhythm driver (guitar or keys); the other holds texture
- every note gets a string, fret, finger and hand position

Each of those decisions is recorded with the reason the rule had for making
it, and the plan sheet prints them as a `Why` table: one row per bar of chords,
one per section, the key, the styles, and the notes that had to be moved out of
another part's way. A chord says how many of the bar's melody notes it holds
and, when another chord holds more and it won anyway, what decided it instead.
The reason is built from the same numbers as the score, so it cannot drift from
the arrangement it explains.

The framing comes from Forsyth and Bello's FST harmonisation work (DAFx 2013),
which writes harmonisation as inspectable if-melody-X-then-Y rules rather than a
score, and from Ebcioğlu's CHORAL (1988), where the point of a rule set is that
a musician can audit it.

## Ten instruments, and what each one will not do

| instrument | range | voices | what it cannot do | load in Live |
| --- | --- | --- | --- | --- |
| electric guitar | 40-76 | 4 | stretch past a 12-semitone hand, hold a note shorter than a pick stroke | Electric Guitar, or any amp sim |
| acoustic guitar | 40-76 | 5 | the same, and a chord is rolled rather than struck flat | Acoustic Guitar |
| electric bass | 28-45 | 2 | more than a two-string double stop, more than one hand position per shift | Electric Bass |
| drum kit | GM map | 4 | five limbs, or a hit shorter than a sixteenth | Drum Rack, Session Drums |
| percussion | GM map | 2 | more than two hands | Percussion, Latin Percussion |
| piano | 36-96 | 10 | a stretch wider than a tenth, or two hands beyond that | Grand Piano |
| electric piano | 36-96 | 10 | the same, softer | Electric |
| organ | 36-96 | 10 | dynamics at all: the note is on or off | Drawbar organ rack, Analog |
| string section | 48-91 | 5 | re-bowing a ringing note, or playing with no gap to change bow | Orchestral Strings |
| brass section | 45-84 | 4 | a phrase without breathing, or re-hitting a ringing note | Orchestral Brass |

## The string section

The strings are not one pad. Asked for the string section on the harmony role,
`humppa/section.py` writes three players instead of a chord: a cello underneath,
a viola under the sung line and a violin over it, each on its own neck and each
with its own bow, so a voice can hold a note for a bar while the cello moves to
the fifth and no voice re-bows a string that is still ringing. The section
reaches the cello's C2, which is lower than the pad it replaces: that is the
section's own register band, and the instrument's entry in the table above is
still the pad's.

The three of them stay three semitones clear of the sung line, and the violin
does not come in until the arrangement lifts. The section's dynamic grows across
the quiet bars to arrive at that lift: a plain MIDI note cannot crescendo inside
itself, so the swell is written bow by bow. The plan sheet says when the violin
entered, how far the section swelled, and what the cello did under it.

The physics is data in `humppa/instruments.py` and enforcement in
`humppa/physics.py`: `apply` fixes a part, `check` verifies a finished one from
scratch. Fretboard instruments get a second check, the hand model below.

## Groove and pocket

The drums are written against the bass, not against the bar grid. The kick
lands on the bass notes that fall on a beat, so it follows a line that plays
somewhere the pattern does not. In a loud section the drums answer once per bar
in the first gap the bass leaves, and stay out of the way where the bass is
playing. Quiet sections get no answers: a sparse part answers nothing.

Pocket is scored rather than argued about. A kick that lands on a bass note is
worth one, a kick in a gap the bass left is worth a half, and a kick a hair off
a bass note is a flam and worth less than nothing. The plan sheet prints the
number and what it is made of:

```
| the drums and the bass | 0.91 | pocket 0.91: the kick and the bass are the same player | rules |
```

The rule that placed a hit says so in the same sheet, bar by bar, next to the
reason for every chord.

## Drum maps

A drum kit has no pitch: the same kick is 36 in General MIDI, something else in
a sample pack, something else again on a hardware machine. humppa writes drums
as roles, kick and snare and hat and the rest, and a map decides which note each
role is written to. GM is the default.

```
python3 -m humppa --demo --drum-map "my kit" --out band.mid
```

A map is plain data, in `~/.humppa/drummaps/<name>.json` or at a path:

```json
{"name": "my kit", "note": "kick and snare swapped", "roles": {"kick": 40, "snare": 38}}
```

Only the roles you name are overridden; everything else stays GM. A map read
from a Drum Rack is the same file, written from the pad names.

## Control profiles

A note that the fretboard placed already says what the hand does to it: a slide
when the first note is still sounding on the same string, a hammer-on or a
pull-off for a one or two fret step inside one hand, a shift when the hand
position changes, an accent on a note hit hard. `humppa/techniques.py` names
those, and a control profile decides what a particular instrument should hear
about them.

```
python3 -m humppa --demo --controls modo-bass-2 --out band.mid
```

The default profile is `none`, which sends nothing: a plain MIDI file stays
plain. `modo-bass-2` turns CC65 on for as long as a slide note sounds, which is
what IK Multimedia's MODO BASS 2 listens for on its LEGATO SLIDE control by
default. It sends nothing for a hammer-on, because the plugin works that out
from the notes themselves.

A profile is plain data, in `~/.humppa/profiles/<name>.json` or at a path:

```json
{"name": "mine", "note": "where it came from",
 "map": {"slide": [{"type": "cc", "cc": 65, "value": 127}]}}
```

A message is either `{"type": "cc", "cc": 65, "value": 127}`, held for as long
as the note sounds, or `{"type": "note", "pitch": 24, "length": 0.1}` for a key
switch. `hold` overrides how long a CC stays on.

The arranger does not write slides yet: it shortens a note rather than letting
it run into the next one, so on the demo `modo-bass-2` sends nothing. The
mapping is here so that writing a slide becomes a change to the arranger, not
to every profile.

## Styles

A style is a rhythm and an articulation, not a sound. Heavy guitar is power
chords on the beat; sparse guitar is one note and a lot of air; fingerpicked
acoustic is a broken chord; a brass pad is a sustained swell. They live in
`humppa/styles.py` as a pattern, a note length and a texture, and every writer
reads them.

## The frequency space

Parts are written one after another against a shared `Space` holding everything
already sounding. A writer asks how far its candidate notes sit from the others
at that instant and takes the pitch with the most room nearest its own register;
a note landing within a semitone of something already there is lifted an octave
or dropped. That, plus the register bands, is the whole of "listen to what the
others are playing": the bass owns the bottom, the guitars the middle, the keys,
strings and brass the top, and nothing doubles another part by accident.

## Voice leading and hand positions

Two goals pull against each other: playing like a human on a physical
instrument, and leaving each instrument its own room. The order is fixed:
**the band decides the space first, the part finds the best fingering inside it,
and the space only widens when nothing playable fits.** Everything below follows
that order, and the report says when a part had to give way.

Voice leading: the next chord is chosen by how little it has to move. Every voice
looks for the nearest note of the new chord, common tones stay put, and a voice
that would collide with its neighbour is pushed to the next chord tone instead of
doubling. Am7 to Dm7 moves each voice 1 to 3 semitones and keeps one tone; G7 to
Cmaj7 keeps two.

Hand positions: the bass and guitar parts are planned over the whole phrase, not
note by note. Every candidate position is a state, every move costs the shift it
needs, and a move that cannot be made in the time available is not allowed at
all, so the planner never strands the hand where the next bar is unreachable.
A note that no position can reach is left out rather than faked.

Register: a voicing that lands on top of another part is moved an octave to the
register with the most room, and only dropped if neither octave is free.

## Feel

Applied last, after the checks, like the acoustic strum: the part is verified on
the grid and then played. `--humanise` (0-1) drifts each note a few milliseconds
and curves velocity, `--swing` (0-1) leans the offbeat eighths late. The
parameter set follows harmonia-m4l; see `THIRD_PARTY_NOTICES.md`.

Meters other than 4/4 are played on their own pulses rather than on the
four-four the patterns were written in (`humppa/meter.py`): 3/4 on its three
beats, 6/8 on its two groups of three eighths (0 and 1.5 quarter notes), 7/8 as
2+2+3, 5/4 on five. The kick marks the first and the last pulse, the snare
answers on the pulse after the first, the hats run through the bar's eighths,
and the bass takes the root on the first pulse and the fifth on the second. The
style still decides the sound; the metre decides where the bar is. The signature
comes from the MIDI file and from the Live set, and the arrangement is written
back in the metre it was made in.

When the Live set has a scale set, the arranger uses that key instead of
detecting one from the notes: any of the scales Live offers, from the seven modes
through harmonic and melodic minor, whole tone and the pentatonics. The chords
come from the scale's own steps, so a Dorian set gets Dorian chords and a
harmonic minor set gets its major dominant. A scale humppa does not know is named
in the plan sheet instead of being arranged in another key.

Three choices are there for the ear. A preparing chord never puts a tone a
semitone from the tune: an E7 under a sung G becomes Esus4, and is dropped if
that rubs too. The hats lean on the beat, and a loud bar gets ghost notes on the
snare. The top note of a keys chord is played over the ones inside it.

## The hand

A four-string bass, E A D G, one finger per fret, index finger on fret *p* and
pinky on *p+3*. A note gets a finger only if that finger is free, and a string
only if that string is not already ringing. While a note is held the hand cannot
move at all, so a flourish over a held root has to be played with the fingers
that are left, in the same position.

The hand travels about 16 frets per second on the bass and 22 on the guitar, and
a shift needs 80 ms of daylight between notes. Approach notes are placed in the
position the next root will need, the way a player plays into the next position.

`validate()` re-checks a finished part from scratch, using nothing but the
written notes: pitch against string and fret, fret against the position, finger
against the fret, two notes on one string, one finger on two frets, and the hand
jumping further than the time allows. Fingerings exist only before the notes
reach Live, which stores pitch, time and velocity.

## Not competing

Checked on the finished arrangement by code that knows nothing about how it was
made:

- **band**: a note outside its register band
- **unison**: two instruments one or two semitones apart at the same time
- **density**: more than three instruments attacking on one sixteenth
- **mud**: two instruments attacking below A2 together
- **line**: an instrument within two semitones of the sung note as it sounds
- **lane**: guitar and keys both playing a short note on the same off-beat

Parts are written to satisfy these: keys lift an octave or drop out rather than
sit a step from the vocal, the guitar drops the top of a power chord rather than
double the singer, and only one of guitar and keys drives a rhythm section.

## What is and is not tested

Tested here: the hand model, the arranger for all five roles, all 28
instrument-and-style combinations, the MIDI writer, the OSC client against a fake
AbletonOSC, the command line end to end, and the device's Node script end to end
(menu items, status line, a real write, and the band in one press) against the
same fake. Every test is listed in the Tests section at the end.

Not tested here, because there is no Live or Max in this environment: whether
the `.amxd` container opens in Live (the format follows the published layout and
round-trips through a reader, but no device has ever been loaded from it), the
Max patcher's presentation layout, and Node for Max itself. If the device does
not appear or comes up empty, the `.maxpat` route above is the fallback.

## Speed

The band is written one part at a time and every part is checked against the
parts already written, so the cost is in that check. All five parts of a band
over the demo line, median of five runs:

| length | notes written | time |
| --- | --- | --- |
| 16 bars | 567 | 13 ms |
| 64 bars | 2 262 | 53 ms |
| 256 bars | 9 040 | 249 ms |

Reproduce with `python3 bench/bench.py`. `.jules/bolt.md` records what was
measured, what changed and what was tried and reverted.

## Limits

Rock first. Mostly one chord per bar, with a second one in loud sections. Other
metres work, but the patterns were written for 4/4. No audio. Rules stay in key
unless asked to explore, in range, inside the instrument's physics and out of
each other's way; they are weak at surprise, phrasing and genre feel, so expect
competent and a bit square. `ROADMAP.md` is the plan for that, and `TODO.md` is
what comes next, known bugs included.

## Layout

```
humppa/          the package: one module per idea
  fretboard.py     notes, strings, frets, the hand, validate()
  harmony.py       key detection, chords, harmonisation of the line
  plan.py          key, sections, register bands, who owns which beats
  parts/           one writer per role
  counter.py       the line that answers a bassline
  physics.py       what the instrument will and will not do
  instruments.py   the ten instruments, as data
  styles.py        the styles, as data
  space.py         the shared frequency space
  voicing.py       voice leading
  positions.py     phrase-level fingering and hand positions
  feel.py          humanise and swing
  meter.py         metres other than 4/4
  collisions.py    the "not competing" checks
  smf.py           the MIDI writer
  osc.py           OSC encode and decode
  live_osc.py      the AbletonOSC client
  live_cli.py      the terminal command that drives Live
  takes.py         every take of a tune, one MIDI file each
  cli.py           the file-in, files-out command
  render.py        the piano roll and the tab
  llm.py           the optional local model, off by default
  arrange.py       one line in, one part out
  band.py          one line in, the whole band out
  song.py          many sections, one band through all of them
  song_cli.py      the song command
  explore.py       wider chord pools: borrowed, mediants, substitutions
  form.py          phrases, repeats, intros and endings read from the line
  decisions.py     what was decided, and why
device/            the Max for Live device
  band.js          the panel: menus, status line, writing into Live
  make_device.py   builds the .amxd from the .maxpat
  test/            a stub Max and Node for Max, for the device tests
tests/             the suite
bench/             the benchmark behind the speed table
demo/              a rendered demo: MIDI, piano roll, tab, plan sheet
.jules/bolt.md     the performance journal: what was measured and changed
```

## Licence

MIT, as in the `LICENSE` file that came with this repository. Third-party
material adapted from other MIT-licensed projects is marked at the point of use
and reproduced with its licence in `THIRD_PARTY_NOTICES.md`.

## Credits

Material adapted from MIT-licensed projects is marked at the point of use and
reproduced with its licence in `THIRD_PARTY_NOTICES.md`.

## Tests

```
python3 -m unittest discover -s tests
```

The suite needs nothing beyond Python; with matplotlib installed it also draws
the piano roll and checks the picture, and without it those checks skip.

More than half of that time is `test_device`, which drives the device's own
script over AbletonOSC's real ports, 11000 and 11001. While you work, run
everything else, and that one on its own before you push:

```
python3 -m unittest $(ls tests/test_*.py | grep -v test_device.py)
python3 -m unittest tests/test_device.py
```

`test_device` skips itself when something already holds port 11000, such as a
running Live or a second copy of the test, so check that it says `OK` without
`skipped`. The other tests that talk to a fake Live pick free ports.

No dependencies and no setup: the tests put the repository root on the path
themselves. They are, in groups:

- **The instrument and the hand** — `test_hand`, `test_physics`, `test_validate`, `test_range`, `test_playability`, `test_techniques`, `test_profile_validation`, `test_controls`: strings, frets, fingers, shifts, and what each instrument can and cannot do.
- **Harmony and key** — `test_harmony_density`, `test_scale`, `test_keys_stabs`, `test_rock_organ`, `test_turnaround`: key detection, chords per bar, root motion by fourth or fifth.
- **The sung line and what answers it** — `test_counter`, `test_taste`, `test_feel`, `test_section_feel`: counter-lines, humanise, swing, and section energy.
- **Arrangement, space and collisions** — `test_arrange`, `test_band`, `test_space`, `test_voicing_positions`, `test_section_contrast`, `test_more_strings`, `test_string_section`, `test_groove`, `test_drums`, `test_drums_parity`, `test_drummap`: the writers, the shared frequency space, voice leading, pocket, and drum maps.
- **MIDI files in and out** — `test_midi`, `test_midi_reader`, `test_midi_writer`, `test_render`, `test_division`, `test_round_trips`: the SMF writer, the piano roll and the tab.
- **The commands** — `test_cli_args`, `test_demo`, `test_demo_line`, `test_default_target`, `test_song`, `test_takes`, `test_takes_files`, `test_slots`: file-in/files-out, the demo line, the song command, every take, slots and takes.
- **Live, OSC and the device** — `test_live`, `test_osc_replies`, `test_panel`, `test_device`, `test_device_engine`, `test_device_wiring`, `test_everything_device`: the OSC client against the fake AbletonOSC, and the device's Node script end to end.
- **Metre, form and sections** — `test_meter_from_file`, `test_metre_patterns`, `test_form`: metres other than 4/4, and sections cut from the line.
- **Exploration and decisions** — `test_explore`, `test_decisions`, `test_queen_voices`: wider chord pools, and every decision with its reason.
- **The suite and the bench** — `test_docs`, `test_llm`, `test_timing`, `test_bench_lines`, `test_listen`, `test_squareness`: the docs stay true, the optional local model, render timing, and the listening bench lines and page.

`tests/fake_live.py` is a small AbletonOSC that reproduces the behaviour that
matters: an occupied clip slot is refused rather than layered over. The device
test needs the real ports 11000 and 11001, so it skips itself when something is
already listening there, as a running Live would be. The
`.github/workflows/tests.yml` workflow runs the suite on every pull request
and on every push to main.
