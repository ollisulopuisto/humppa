# Humppa roadmap

Where this is going and why. What to do next, task by task, is in `TODO.md`.

## The dream

**Be the best band you can have inside Ableton Live.**

You play one line. A band comes in that heard it. It knows where your phrase
breathes, leaves room for it, and quotes it back in the second chorus. You say
"simpler in the verse" and it plays simpler in the verse. You rewrite two bars
of the bass and it keeps your two bars and plays around them from then on. You
press a pad on stage and the whole band drops out on the next downbeat and
comes back in a new key. Afterwards it prints parts that four people can
actually play.

Chord tools suggest chords. Generators hand over a clip and walk away. Humppa
should be the thing neither of them is: **a band that listens, takes direction,
remembers, and plays only what hands can play.**

## What we have that is worth building on

- **Playability.** Hands, bows, breath and limbs are modelled and enforced.
- **Room.** Every part is written against what is already sounding.
- **Reasons.** Every decision can say why it was made, from its own score.
- **Speed.** A 16-bar band takes about 13 ms to write. The engine is not the
  bottleneck, so ideas that need hundreds of candidate bands are affordable.
- **Independence.** Offline, deterministic, standard library only.

In the neighbouring tools we looked at (Somax for Live, PinkAI, LivePilot), the
pages we read do not mention checking playability or explaining choices. That
is a reading of three product pages, not a market study.

## What stands in the way

The README says it best: "competent and a bit square". **The music is the main
risk, not the interface.** A beautiful device around a square band is a
beautiful device nobody opens twice. So musicality has its own phase, comes
before the big UI, and is judged by ear.

The second risk is that no device has ever been loaded in a real Live session.
Everything below is a guess until that has happened.

## Principles

1. **Rules only in the arranging path.** Deterministic, auditable, offline, no
   runtime dependencies.
2. **Playable and collision-free, always.** No feature gets to skip physics.
3. **Your notes are sacred.** What the user edited or locked is never
   overwritten without being asked.
4. **AI is optional, local and advisory.** It may rank or translate; it never
   writes an unchecked note.
5. **Honest verification.** Nothing is "working in Live" until it was seen in
   Live, and the version is written down.
6. **Better means heard.** A musical change needs a listening comparison, not
   only a green suite.

## How we will know

Targets, not results. None of these has been measured in Live yet.

| what | target |
| --- | --- |
| install to first band, new user, no terminal | under 2 minutes |
| WRITE to clips in Live, 16 bars | under 300 ms |
| a dial turn to a changed part | under 100 ms |
| blind A/B, new version against the last release | preferred by more than half the listeners |
| notes the user keeps after a session | rising release over release |
| parts a real player can sight-read and play | all of them |
| a full gig set without a stuck note or a missed bar | one, then ten |

## Three front doors, one band

Live offers three places to stand. They are good at different things, and the
old plan asked the wrong ones to do the wrong jobs.

| door | best for | what we know | what we do not |
| --- | --- | --- | --- |
| **Extension** (right-click a clip) | "make a band from this", whole songs, whole-Set edits | Runs on Node.js, once per trigger, then stops. Public beta from Live 12.4.5, Suite only. [Official page](https://www.ableton.com/live/extensions) | Creating tracks and scenes, undo, licence to redistribute. Spawning Python is reported possible by [a third party](https://github.com/chris-arsenault/ableton-extensions/blob/main/docs/extensions-sdk.md), not by Ableton |
| **Max for Live device** | Playing live, dials, automation, Push, following you | The Live Object Model can create Session and [Arrangement clips](https://docs.cycling74.com/apiref/lom/track/), [take lanes](https://docs.cycling74.com/apiref/lom/takelane/), and read [drum pad names](https://docs.cycling74.com/apiref/lom/drumpad/) and the scale | Anything about our own device in a real session |
| **MIDI Tool** (Clip View, Generate / Transform) | One part, one clip, instant preview | [Synchronous](https://docs.cycling74.com/userguide/m4l/live_miditools/); the docs advise against `node.script` inside it | Whether it can write to more than the clip in focus |

What follows from that:

- **The Extension may be the best first impression**: no device to load, no
  AbletonOSC, and "run once" is exactly what WRITE is. Spike it early, ship it
  only when the SDK is stable and its licence allows it.
- **The device is the instrument.** It earns its place by being played.
- **MIDI Tools need an engine inside Max**, because Python is out of process.
  That means porting a role to JavaScript, which is a real cost. See Phase 6.
- **AbletonOSC stays** for the terminal and for tests, and stops being a
  requirement for everyone else.
- **Live 13** is announced for early 2027. Re-check every row above on it.

---

## Phase 0: Solid ground

*Green, honest, and seen in Live once.*

- Finish and commit the exploration work; fix the bugs listed in `TODO.md`.
- First session in a real Live 12, both devices, every quirk written down.
- Measure where the time between WRITE and sound actually goes.
- Three short spikes, one per front door, each ending in a yes or a no.

**Done when** a stranger's Mac can go from download to a playing band, and CI is
green on the commit that did it.

## Phase 1: Zero friction

*Drag it in. Press one button.*

- **Native Live bridge.** Read and write clips, tracks, scenes, tempo, metre and
  scale through the Live Object Model. No Remote Script.
- **The Set is the settings.** Pad names become the drum map, device names pick
  the instrument and control profile, the scale sets the key.
- **Writes the whole take.** Strings, brass, percussion and the counter-line
  reach Live, not only the four core parts.
- **One undo.** A band is one press, so it is one undo. The LOM page documents
  no undo grouping, so this needs a spike before it is a promise.
- **State lives in the `.als`.** Reopen the Set and the panel is as you left it.
- **One file to install**, which finds or carries its own Python.
- **Warm worker, if the measurements ask for it.** Starting Python and importing
  the package costs about 45 ms here, and a whole 16-bar file command 76 ms. If
  AbletonOSC or Live is the slow part, a worker will not help WRITE. It will
  matter for dials.

## Phase 2: A band worth listening to

*From competent to "play that again". The phase everything else depends on.*

- **The listening bench.** A fixed set of lines across tempos, metres, keys and
  genres; every change renders before and after; blind A/B page; results kept in
  the repository. Beside it, numbers that catch squareness: repetition, syncopation,
  density contour, register contour, how often a fill is the same fill.
- **Motif memory.** Find the line's hook, then use it: the guitar answers with
  its rhythm, the bass quotes its contour, the last chorus plays it in unison.
- **Arrangement moves, not only parts.** Stops, pushes, unison hits, pedal
  points, breakdowns, pickups, a bar where only the bass plays. What people
  remember about a band is mostly this.
- **Phrasing.** Parts breathe where the line breathes, and long notes go
  somewhere.
- **Write many, keep one.** At 13 ms a band, write fifty and keep the best by an
  inspectable score. Still deterministic, still explained.
- **Real bass slides**, ghost notes, drags and chokes, so articulation profiles
  have something to say.
- **Tension and release** (`humppa/tension.py`). Score each bar from harmonic
  distance, dissonance with the line, density, register and cadence pull. Arcs
  per section: `build`, `sustain`, `release`, `false-cadence`, `slow-burn`,
  `drop`. Build swells, subdivides and climbs; release thins, simplifies and
  lands. One `Tension` control moves all of it.

**Done when** listeners who do not know which is which prefer the new band.

## Phase 3: It takes direction

*The difference between a generator and a bandmate.*

- **Your edits are sacred.** Humppa remembers what it wrote, reads back what you
  changed, treats those bars as locked and rearranges around them.
- **Lock anything.** A bar, a part, a chord, a rhythm. Regenerate the rest.
- **Plays with what is there.** Existing bass, chords or drums in the Set go into
  `Space` as members of the band, and humppa fills the empty chairs.
- **Direction in plain words.** `simpler`, `push it`, `drums out for two bars`,
  `less busy under the vocal`, `open up the last chorus`. A fixed, documented
  vocabulary mapped to rules. A local model may translate free text into that
  vocabulary and nothing else.
- **Players with personality.** A drummer who lays back and hates crashes; a
  bassist who walks whenever nobody stops them. Traits as plain data: pick your
  line-up, share your line-up.
- **It learns your taste, in the open.** Delete the fill three times and it offers
  to stop writing it. Kept in a local file you can read, edit and delete.
- **Why, and what else.** Click a chord, see the score, take the runner-up.

**Done when** someone finishes a song without starting a part over from nothing.

## Phase 4: Harmony without limits

*From four safe chords to somewhere you would not have gone.*

- **Exploration that is heard.** Widening the pool is not enough: on the demo
  line `mild` and `adventurous` give the same chords today, because the scorer
  rarely lets the new ones win. Exploration has to change the scoring too.
- **Named pools**: `diatonic`, `rock`, `jazz`, `modal`, `chromatic`, `radiohead`,
  with blends (70 % diatonic, 30 % chromatic mediants).
- **Progression paths** from key, length, pool, smoothness and surprise, with or
  without a line.
- **Your chords, its band**: `--chords "Am | Fmaj7 | C#m7 | E7sus4"`, with holes
  (`Am | ? | ? | E7`) for it to fill.
- **Suggest next** (`humppa/suggest.py`): ranked next chords with reasons, in the
  terminal and in the panel. Optional mood words, ranked by a local model from
  candidates the rules already accepted.
- **Reharmonise the second time.** Same tune, chorus three, new chords under it.

## Phase 5: From line to song

*Nobody needs another four-bar loop.*

- **MIDI to song.** Real tempo, metre and pickup; sections found from the line
  with `humppa/form.py`; a take, an arc and a key for each.
- **Song file.** `.humppa.json`, versioned: sections, takes, arcs, key changes,
  instruments, locks. Renders the same way every time and diffs well in git.
- **Scenes are sections.** One press fills Session View: verse, chorus, bridge,
  outro, with fills and approach notes at every seam.
- **Print to Arrangement**, sections laid end to end. Locators need a workaround:
  the LOM only toggles one at the current playback position.
- **Takes on take lanes**, ready to comp.
- **Endings, intros and transitions** as things it knows how to write.
- **Take it to rehearsal.** Lead sheet, tab, drum chart and MusicXML. The parts
  are already playable, so hand them to people.
- **Write songs together.** One file per section, `humppa song merge`, and a
  report on every seam: register jumps, key changes, clashes.

## Phase 6: The studio window and the instrument

*When the music deserves the interface.*

- **Device strip** with native Live controls: source, mode, take, explore,
  tension, feel, **WRITE**, **NEXT TAKE**, **LAUNCH**.
- **Pop-out studio** (`jweb`): chord timeline with locks and audition, a tension
  curve you draw, fretboard with hand positions, pocket meter, a map of who
  occupies which register, and the Why inspector.
- **Push** through `live.banks`: a Band page and a Parts page. Every trigger
  mappable and automatable.
- **MIDI Tools**, if the spike says yes: one role ported to JavaScript, held to
  the Python by a shared set of golden lines. Python stays the source of truth.
  Port a second role only if people use the first.
- **Push standalone** depends on that port and on what Node and `jweb` do there,
  which we have not been able to confirm. No promise until tested on hardware.

## Phase 7: On stage

*The band-leader.*

- **Performance state** (`humppa/perform.py`): section, take, key, tension, mutes,
  in time with Live's transport.
- **Everything lands on the bar.** Next take, **FILL**, **BUILD**, **DROP**,
  **MODULATE** and **STOP**, queued to the next bar or four.
- **Prepared, not improvised at the last moment.** The next bars are always
  already written, so a slow computer plays something safe rather than nothing.
- **Follow me.** Live MIDI in, key and energy out, companion parts on the next
  bar. Then call and response: you play two bars, it answers two.
- **Big pads** readable from two metres, and OSC in (`/humppa/energy`,
  `/humppa/tension`, `/humppa/take`) for pedals, touch surfaces and followers.

**Done when** somebody has played a paid gig with it.

## Phase 8: Everybody's band

- **Style packs as data**: patterns, voicings, line-up, traits, licence. Anyone
  can write one without touching Python.
- **The first pack is the name on the tin.** Humppa, jenkka, polka, Finnish
  tango, waltz, with accordion and tuba under real physics: bellows and breath.
  Written with people who play it.
- **Then** soul, bossa, afrobeat, country, metal, each with a player who knows.
- **Examples that play themselves**: ambient drone, four-piece rock, 7/8, a
  modulating song, one melody through five harmonic pools.
- **The library.** Stable `humppa.harmony`, `humppa.rhythm`, `humppa.takes` and
  `humppa.playability`, typed, on PyPI, with `docs/toolkit.md`.
- **Other machines.** The MPC Sample route is in `docs/design-melodee-page.md`.

---

## Milestones

| milestone | phases | the moment it is real |
| --- | --- | --- |
| **M1 First sound** | 0, 1 | A stranger drags it in and a band plays, without a terminal |
| **M2 Worth hearing** | 2 | Blind listeners prefer it to M1 |
| **M3 Bandmate** | 3, 4 | You edit, it keeps your edit and plays around it |
| **M4 Songwriter** | 5 | One line becomes a three-minute song and a set of charts |
| **M5 Instrument** | 6, 7 | Somebody plays a gig with it |
| **M6 Everybody's** | 8 | A style pack by somebody we have never met |

Order matters more than dates. Spikes may run early; features do not jump the
queue ahead of M2.

## What we will not do

- Generate audio, or imitate a named living artist's recordings.
- Require an account, a cloud service or a network connection.
- Put a model in the arranging path.
- Add a control nobody can hear.
- Promise Push standalone, MIDI Tools or an Extension before its spike says yes.

## Bets that could be wrong

| bet | we would change course if |
| --- | --- |
| Rules can sound alive | Phase 2 stalls in blind listening after real effort |
| The Extensions SDK becomes stable and allows redistribution | It stays beta or the licence says no; the device carries M1 alone |
| People want to keep and edit, not regenerate | Users press NEXT TAKE and never touch a note |
| Python on the user's machine is acceptable | It is the most common failed install; then bundle it, or port |
