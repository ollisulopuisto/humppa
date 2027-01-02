# Bolt journal

Rules-only arranger, no dependencies. Every entry was measured before and after
under the same conditions (same machine, same process order, 5 reps, median
reported) and kept only when the win beat run-to-run noise. Nothing here has
been tried inside a real Ableton Live or Max session.

Two benchmarks, both in `arrange`:

- one role: the demo line repeated to length, harmony role, piano
- the whole band: bass, electric guitar, piano, brass, drum kit, each written
  against the parts before it, which is what the device does when the band is
  arranged

## 2026-12-29 - Space.sounding: linear scan -> time-bucketed index

**Learning:** the shared Space answered "what is sounding at this moment" by
walking every note of every part already written, and the writers ask that once
per candidate pitch. That is the whole reason arrangement time grew faster than
the music did.

**Action:** any query that walks a growing collection needs an index built when
the collection is filled, not a scan at query time. `humppa/space.py` now
files each note under the 0.25-beat slots it sounds through.

| case | before | after |
| --- | --- | --- |
| one role, 16 bars | 4.7 ms | 3.9 ms |
| one role, 64 bars | 41.0 ms | 17.3 ms |

Checked with a randomized equivalence run against the old scan: 200 random
spaces, 60 windows each, 12,000 windows, 0 mismatches.

## 2026-12-29 - harmony: cut the bar out of the line once, not once per chord

**Learning:** `harmonise` scored every candidate chord for a bar by re-cutting
that bar's notes out of the whole line, so the same filter ran 27 times per bar.

**Action:** group the line by bar once and hand each candidate the same slice.
800 randomized `harmonise` cases compared against the old code, 0 mismatches.
One role, 64 bars: 17.3 -> 10.0 ms.

## 2026-12-29 - Space.gaps: one look per window, not per pitch

**Learning:** `clearance` per candidate pitch re-walked the same window. The
callers that matter (`_fit_register`, `_take`) ask about several pitches at once.

**Action:** `Space.gaps(pitches, start, dur)` answers the whole set from one
look at the window. One role, 64 bars: 10.0 -> 8.8 ms.

## 2026-12-29 - Space: remember the answer per window

**Learning:** the same window is asked for repeatedly while a part is written,
once per candidate and again in the last pass.

**Action:** `sounding` keeps its answer until a part is added. One role, 64
bars: 8.8 -> 7.7 ms. Covered by `tests/test_space.py`, including the case that
matters: adding a part must clear the answers.

## 2026-12-29 - Chord.pcs: build each pitch-class set once

**Learning:** `pcs` rebuilt a tuple on every access, and the scorer touched it
twice per note.

**Action:** cache it per (root, quality). One role, 64 bars: 7.7 -> 7.3 ms.

## 2026-12-29 - fretboard.validate: keep a running list of what is ringing

**Learning:** the hand-shift check rebuilt the "notes still ringing" list from
the whole part for every consecutive pair, which is quadratic in the part.

**Action:** advance a cursor and drop notes as they end. Whole band, 32 bars:
48.1 -> 40.6 ms; 64 bars: 115.9 -> 98.7 ms. 200 randomized `validate` cases
compared against the old code, 0 mismatches.

## 2026-12-29 - make_plan: build the plan once per line, not once per part

**Learning:** the device arranges one role per press, and every press rebuilt
the same plan: key detection and the chord search over the whole line, five
times for five parts. This was the largest single waste in the device's path.

**Action:** keep the latest plan's key and chords, keyed by the line and the
settings, and rebuild a fresh `Plan` around them so nothing is shared mutable.
Whole band: 16 bars 18.0 -> 15.7 ms, 32 bars 35.2 -> 32.6 ms, 64 bars 72.8 ->
65.9 ms. Demo MIDI, tab, PNG and plan stay byte-identical.

## 2026-12-29 - physics._make_room: stop scanning what has been written

**Learning:** each chord looked for the previous chord's end by scanning every
note written so far. On a long bowed or brass part that is quadratic.

**Action:** carry the previous chord's end. On a single 500-note part 7.0 -> 0.9
ms, on 2000 notes 99.8 -> 3.6 ms. At demo sizes it is inside noise, so it is
kept for the shape of the part, not for the demo. 400 randomized cases
compared against the old code, 0 mismatches.

## 2026-12-30 - physics.apply: no tail slices in the voice loops

**Learning:** both loops in `apply` that look ahead in the part walked
`kept[index + 1:]`, which copies the whole rest of the list before the first
element is even looked at. The cost grows with the square of the part, so it is
invisible on the 64-bar benchmark and obvious on a real session: the guitar
part is 3 055 notes and the drums 3 424.

The first loop was tried before and reverted as neutral, measured at 64 bars
only. That was the wrong size to judge it at: at 64 bars the copies are cheap
enough to vanish into noise, at 256 bars they were a seventh of the whole band.

**Action:** walk the index instead of slicing the tail. The second loop, which
looked for the next note on the same pitch, now stops at the first match,
because the notes are in start order and the first later note on a pitch is the
nearest one.

| case | before | after |
| --- | --- | --- |
| whole band, 16 bars | 13.3 ms | 13.3 ms |
| whole band, 64 bars | 55.2 ms | 53.4 ms |
| whole band, 256 bars | 289.5 ms | 248.8 ms |

`physics.apply` itself, whole band at 256 bars: 77.5 -> 42.3 ms. Checked with
300 randomized parts (every instrument, 0 to 60 notes, pitches up to three
semitones outside the range) compared note for note against the old code, and
200 randomized `check` calls: 0 mismatches. The demo MIDI, tab, plan and piano
roll are byte-identical.

## Tried, measured, reverted

- **Nearest neighbour by bisect** in `Space.gaps`: sorting the sounding pitches
  per window costs more than the short linear scan it replaces. Whole band, 64
  bars: 72.8 -> 74.2 ms. Reverted.
- **Quarter-beat buckets for the unison check** in `collisions.check`: building
  the per-part slot maps costs more than the pair loops save at these sizes,
  and the bucketed version could report the same pair twice. Whole band, 64
  bars: 72.9 -> 74.5 ms. Reverted.
- **Batching `_avoid` by window**: notes that share a window already hit the
  window cache, so grouping them first is pure overhead. 65.9 -> 68.9 ms.
  Reverted.
- **Replacing the tail slice in `physics.apply`** with an index walk: neutral
  at 64 bars (73.0 vs 72.9 ms), reverted then, shipped on 2026-12-30 once it
  was measured at 256 bars, where the copies cost real time.
- **Skipping the second `physics.apply`** when the last pass moved nothing:
  `apply` is not idempotent for bowed instruments (strings drift on a second
  pass), so the shortcut would change the music. Rejected without shipping.
- **Caching whole arrangements per (line, role, style)**: repeat presses would
  be free, but the returned Plan and Part are mutable and shared objects across
  calls are a correctness trap for no gain, because a real session presses
  different buttons. Rejected.

## 2026-12-31 - positions.plan path copying: quadratic on paper, too small to matter

**Learning:** replacing the per-candidate path copy with back-pointers changed
nothing in the output (3000 random phrases) but only took `plan` from 18.2 to
17.1 ms at 256 bars, about 0.2% of the band. List copies are C-fast. Rejected.
The other growing walks seen at 1024 bars (`parts._follow_the_bass`,
`Plan.section_of`) are a few percent there and less at real sizes.

**Action:** do not revisit these unless real sets get past about 1000 bars.

## Where the time goes now

Whole band at 256 bars: `parts.bass_part` 23%, `physics.apply` 17%, `_avoid`
11%, `feel.humanise` 11%, `parts.guitar_part` 9%, `collisions.check` 8%,
`fretboard.validate` 7%, `parts.keys_part` 5%, the rest spread across the
writers. Nothing there is a jump; the jumps are listed above.

## 2026-12-31 - Two passes over the plan: walk the line per bar -> file it once

**Learning:** `add_second_chords` and `record_reasons` each asked for one bar's
notes and walked the whole line to find them, so both grew with bars times
notes. At 256 bars that walk was about a fifth of the time the arranger spent.
**Action:** file the line by bar once, with the bar test unchanged
(`start - 1e-6 <= note.start < start + bar_len - 1e-6`), and let both passes
read the filed list. The second-chord pass keeps its own window: it still looks
only at the second half of the bar, filtering the filed list, because a note a
step over the new root stops the preparation only where the preparation sounds.
Bench, median of 5: band at 256 bars 394.5 ms -> 313.1 ms, one role at 256 bars
45.1 ms -> 32.3 ms; 64 and 16 bars improve with it. Sixty seeded random lines
arrange identically to the code before the change.

## 2026-12-31 - The press was waiting on Live, not on the arranger

**Learning:** every entry above is about milliseconds of arranging, and a press
spent seconds asking. AbletonOSC reads its socket once per 100 ms tick, so one
question at a time costs a tick each: 185 ticks for a band in a 16-track set
with three clips a track. It drains the whole socket on each tick, so questions
sent together share one.
**Action:** `osc.Client.ask` sends a batch and matches the replies; `describe`
is three batches. New reads of the set go in one of them, never in a loop of
`query`. Band press against a fake Live with a 100 ms tick, median of 3 to 5,
the same clips written: one track 2.14 -> 0.76 s, five 4.16 -> 0.65 s, sixteen
with three clips each 19.68 -> 0.75 s. Not timed in a real Live yet.

## 2026-12-31 - Seven ticks to four: read notes only where they are needed

**Learning:** the arranger is about 14 ms of a press; the ticks are the rest. A
press read every note in the set to use one clip, asked for the target slots it
had already read, and asked for the scale on its own. macOS sends no datagram
over 9216 bytes, so one clip of some 430 notes anywhere in the set also made
Live fall silent and the press fail.
**Action:** `describe` is two batches without notes, `read_notes` fetches the
source's in 16-beat slices, and the write is the fourth tick. Band press, whole
process, fake Live with a 100 ms tick, median: one track 0.82 -> 0.48 s, five
0.69 -> 0.38 s, sixteen with three clips 0.80 -> 0.38 s, fifty with four 1.89 ->
0.39 s, the same clips written. What is left is Live's tick, not humppa.
**Tried:** 256 questions a batch for notes too. Full-size answers overran the
socket buffer in 3 of 20 bursts; 64 a batch lost none in 100. Keep `BIG_ANSWERS`
for anything whose answer can fill a datagram.

## 2027-01-02 - make_plan: cache sections, reasons and second chords too

**Learning:** `_PLAN_CACHE` kept key and chords, but every cache hit still
re-ran `build_sections` (`form.build_form`), `record_reasons` (`explain_chord`),
and `add_second_chords`. `form.build_form` weights bar activity by
`note.velocity`, so caching sections requires `note.velocity` in
`_line_signature`.

**Action:** cache the built `(chords, sections, halves, decisions)` tuple and
return a fresh `Plan` with copied `Section` objects and fresh lists. Bench
(9 reps, median): `band` 16 bars 17.4 -> 11.5 ms, 64 bars 62.3 -> 46.6 ms,
256 bars 256.4 -> 226.3 ms; `role` 16 bars 2.3 -> 1.2 ms, 64 bars 8.1 -> 4.8 ms,
256 bars 27.1 -> 20.0 ms. Demo MIDI is byte-identical; 60 randomized lines
matched cold vs warm with 0 mismatches.
