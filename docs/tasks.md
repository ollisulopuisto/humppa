# Bounded Tasks for Smaller LLMs

Derived from `ROADMAP.md` (Phases 2–5) and `TODO.md`, written using the
7-field template in `docs/guardrails-and-tasks.md`.

Hand **one task at a time** to a smaller/faster model (1 task = 1 branch = 1 PR).
Each slice touches 1–3 named files, reuses existing helpers, includes positive
and adversarial negative tests, and ends with `python3 scripts/verify_branch.py`.

> **Not for smaller LLMs (keep with a human or frontier model):**
> Real Ableton Live 12 session testing, Extension / LOM / MIDI Tool spikes,
> Push standalone tests, `jweb` pop-out studio UI design, live stage transport
> scheduling (`humppa/perform.py`), and any change that alters `demo/band.mid`
> without a listening-bench A/B check.

---

## 1. Motif finder and rhythm fit (Phase 2)

- **Goal:** Add a pure hook detector (`find_hook`) and gap rhythm scaler (`rhythm_fit`) so later writers can quote the line's most repeated bar.
- **Branch:** `feat/motif-hook` off `origin/main`
- **Files to touch:** `humppa/motif.py` (note: an untracked WIP draft may exist locally — verify `max(repeated)`!), `tests/test_motif.py`
- **Reuse:** `humppa.fretboard.Note` (do not define a new note dataclass)
- **Acceptance tests:**
  - Positive: a 4-bar line where bar 0 and bar 2 share the same rhythm and transposed contour returns `Hook(bar=0, occurrences=(0, 2), ...)`; if bar 1 and bar 3 repeat 3 times vs 2 times, `max(repeated)` picks the most repeated bar and ties go to the earliest bar.
  - Positive: `rhythm_fit(hook, gap_len)` scales onsets/durations to fit `gap_len` on the 16th-note grid and returns at least 2 notes.
  - Adversarial negative: empty line, `bars <= 0`, single-note bars, or `gap_len <= 0` return `None` / `[]` cleanly without crashing.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/band.py`, `humppa/parts/*`, `ROADMAP.md`, `TODO.md`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 2. Opt-in bass slides (Phase 2)

- **Goal:** Add an opt-in `slides: bool = False` option to `bass_part` that extends a bass note slightly into the next note on the same string (different fret) so `techniques.annotate` emits `"slide"`.
- **Branch:** `feat/bass-slides` off `origin/main`
- **Files to touch:** `humppa/parts/bass.py` (`bass_part`), `tests/test_techniques.py`
- **Reuse:** `humppa.positions.plan`, `humppa.techniques.annotate`, `humppa.fretboard.validate`
- **Acceptance tests:**
  - Positive: with `slides=True` on a 4-bar driving bass line containing same-string fret changes, `techniques.annotate(part.notes, bpm)` contains at least one `kind == "slide"` technique.
  - Adversarial negative: with default `slides=False`, output is byte-identical to `main` (`demo/band.mid` unchanged), and no slide is created across different strings or onto the same fret.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/techniques.py`, `humppa/feel.py`, `demo/band.mid`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 3. Arrangement moves: stops and bass-only drops (Phase 2)

- **Goal:** Add pure helper functions `stop_bar` (silence all parts after a beat inside a bar) and `solo_role` (drop every other role for a bar) to apply arrangement moves without touching writers.
- **Branch:** `feat/arrangement-moves` off `origin/main`
- **Files to touch:** `humppa/moves.py` (new), `tests/test_moves.py` (new)
- **Reuse:** `humppa.fretboard.Note` (preserve `string`, `fret`, `finger`, `position`, `velocity`, `role`, `source` when trimming)
- **Acceptance tests:**
  - Positive: `stop_bar(parts, bar=3, beat=1.0, bar_len=4.0)` trims notes ringing past beat `13.0` to end at `13.0` and drops notes starting in `[13.0, 16.0)`.
  - Positive: `solo_role(parts, role="bass", bar=4, bar_len=4.0)` keeps `bass` intact and removes all notes in bar 4 from every other role.
  - Adversarial negative: notes in adjacent bars are untouched; out-of-range `bar < 0` or `beat < 0` or `beat >= bar_len` raises `ValueError`; unknown `role` raises `KeyError`.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/band.py`, `humppa/parts/*`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 4. Bar-by-bar tension scorer and arc curves (Phase 2)

- **Goal:** Add `humppa/tension.py` with `score_bars(plan, line)` (0.0–1.0 tension per bar from chord rubs, density, and dominant preparation) and `arc_curve(bars, kind)` for named section arcs.
- **Branch:** `feat/tension-curves` off `origin/main`
- **Files to touch:** `humppa/tension.py` (new), `tests/test_tension.py` (new)
- **Reuse:** `humppa.plan.Plan`, `humppa.harmony.rubs`, `humppa.harmony.second_chord`
- **Acceptance tests:**
  - Positive: `arc_curve(8, kind)` returns length 8 with all values in `[0.0, 1.0]` for each of `build` (non-decreasing), `release` (non-increasing), `sustain` (constant), `false-cadence`, `slow-burn`, and `drop` (sharp dip after peak).
  - Positive: a bar with a melody note rubbing the chord or a prepared second chord scores higher than an empty diatonic bar.
  - Adversarial negative: `bars <= 0` returns `[]`; unknown `kind` raises `ValueError`; empty `line` still returns valid `[0.0, 1.0]` scores without division by zero.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/arrange.py`, `humppa/band.py`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 5. Multi-seed band ranker: write many, keep one (Phase 2) — done, over takes

> Built as `humppa/rank.py` over the eight takes. Seeds are not worth ranking:
> twenty of them gave the same notes on 18 of the 20 bench lines. More candidates
> need writers that vary more, which changes the music and needs a listening test.

- **Goal:** Add `humppa/rank.py` with deterministic `best_band(line, ..., seeds=range(1, 11))` that arranges candidate bands, scores each transparently (clashes, physics problems, squareness), and returns the winner plus ranked score breakdown.
- **Branch:** `feat/rank-candidates` off `origin/main`
- **Files to touch:** `humppa/rank.py` (new), `tests/test_rank.py` (new)
- **Reuse:** `humppa.band.arrange_band`, `humppa.physics.check`, `humppa.fretboard.validate` (do not reimplement validators)
- **Acceptance tests:**
  - Positive: calling `best_band` twice with the same `seeds` returns the exact same winning seed and score table; winner has `findings == []` and lowest penalty score across candidates.
  - Adversarial negative: empty `seeds` raises `ValueError`; a single-seed run returns that candidate cleanly with its full score dictionary (`clashes`, `problems`, `total`).
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/band.py`, `humppa/arrange.py`, `demo/band.mid`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 6. Bar locks: keep edited bars untouched (Phase 3)

- **Goal:** Add `humppa/locks.py` with `apply_locks(original_notes, fresh_notes, locked_bars, bar_len)` so user-edited/locked bars survive regeneration while earlier notes cannot ring into a locked bar.
- **Branch:** `feat/bar-locks` off `origin/main`
- **Files to touch:** `humppa/locks.py` (new), `tests/test_locks.py` (new)
- **Reuse:** `humppa.fretboard.Note`
- **Acceptance tests:**
  - Positive: notes in `locked_bars` come verbatim from `original_notes`; unlocked bars come from `fresh_notes`; an unlocked note starting before a locked bar and ringing across its boundary is trimmed to end at `bar * bar_len`.
  - Adversarial negative: empty `locked_bars` returns `fresh_notes` unchanged; negative bar index or `bar_len <= 0` raises `ValueError`; notes from `fresh_notes` inside locked bars are completely dropped.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/band.py`, `humppa/live_cli.py`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 7. User chord progressions with `?` holes (`--chords`) (Phase 4)

- **Goal:** Add `parse_progression(text)` in `humppa/harmony.py` and `--chords` in `humppa/cli.py` so users can pass `"Am | ? | F | E7"`, locking stated chords and letting `harmonise` fill only the `?` bars.
- **Branch:** `feat/user-chords` off `origin/main`
- **Files to touch:** `humppa/harmony.py` (`parse_progression`), `humppa/cli.py` (`--chords` argument and plan override), `tests/test_chords_flag.py` (new)
- **Reuse:** `humppa.harmony.parse_chord`, `humppa.harmony.harmonise` (do not write a second chord parser)
- **Acceptance tests:**
  - Positive: `parse_progression("Am | ? | Fmaj7 | E7")` returns `[Chord(9, "m"), None, Chord(5, "maj7"), Chord(4, "7")]`; running `cli.main` with `--demo --chords "Am | ? | F | E7"` keeps bars 1, 3, and 4 locked while harmonising bar 2.
  - Adversarial negative: invalid chord symbol (e.g. `"Am | H7"`) or empty string raises `ValueError` with the offending token; when `--chords` is omitted, `demo/band.mid` stays byte-identical.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/explore.py`, `demo/band.mid`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 8. Next-chord suggester (Phase 4)

- **Goal:** Add `humppa/suggest.py` with `suggest_next(previous, key_tonic, mode, *, line_bar=None, explore=None, limit=5)` returning ranked `(Chord, float, str)` suggestions with human-readable reasons.
- **Branch:** `feat/suggest-next` off `origin/main`
- **Files to touch:** `humppa/suggest.py` (new), `tests/test_suggest.py` (new)
- **Reuse:** `humppa.harmony.chord_pool`, `humppa.harmony.second_chord`, `humppa.harmony.explain_chord`, `humppa.explore.pool_for`
- **Acceptance tests:**
  - Positive: returns at most `limit` unique chords sorted by descending score, each with a non-empty reason string; the dominant preparation of `previous` or a strong fourth/fifth resolution ranks above distant unused chords.
  - Adversarial negative: `limit <= 0` returns `[]`; does not immediately repeat `previous` unless the pool has only 1 chord; unknown `explore` level falls back cleanly to diatonic pool without raising.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/cli.py`, `humppa/arrange.py`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 9. Versioned `.humppa.json` song file round-trip (Phase 5)

- **Goal:** Add `save_song(song, path)` and `load_song(path)` to `humppa/song.py` using version `1` JSON so songs diff cleanly in git and reload identically.
- **Branch:** `feat/song-json` off `origin/main`
- **Files to touch:** `humppa/song.py` (`save_song`, `load_song`, `SONG_FORMAT_VERSION = 1`), `tests/test_song_json.py` (new)
- **Reuse:** `humppa.song.Song`, `humppa.song.Section`, `humppa.band.TAKES`
- **Acceptance tests:**
  - Positive: saving and loading a multi-section `Song` (including `key_change`, `take`, `instruments`, `radiohead`) preserves every field identically and produces identical arranged note counts.
  - Adversarial negative: malformed JSON, missing/unsupported `"version"` (e.g. `99`), unknown top-level keys, `bars <= 0`, or out-of-range `take` index raises `ValueError` with a clear message.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `humppa/song_cli.py`, `humppa/band.py`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`

## 10. Document running fast vs fixed-port AbletonOSC tests (`TODO.md` housekeeping)

- **Goal:** Document in `README.md` how to run the fast pure-Python test subset separately from the tests that bind AbletonOSC's fixed UDP ports `11000`/`11001`.
- **Branch:** `docs/fast-test-split` off `origin/main`
- **Files to touch:** `README.md` (Testing section only)
- **Reuse:** exact existing test file names in `tests/` (verify with `rg -n "11000|11001" tests/`)
- **Acceptance tests:**
  - Positive: `python3 -m unittest tests/test_docs.py` passes, and the documented fast command runs in a few seconds with exit code 0.
  - Adversarial negative: do NOT state any numeric test count in `README.md` or `AGENTS.md` (`tests/test_docs.py` enforces this).
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `tests/*`, `humppa/*`, `AGENTS.md`, dependencies
- **Verify:** `python3 scripts/verify_branch.py`
