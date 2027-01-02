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

## Development principles

### Architecture
- One source of truth per piece of data. Everything else is a projection of it.
  Never require the same data to be maintained in two places.
- Use APIs, CLIs or MCP for integrations. Do not automate a browser when an
  interface exists.

### Scope
- Build for the main use case first. Name what is out of the MVP and leave it
  out.
- Plan before implementing when the work involves architecture. Write decisions
  down, including rejected options.
- Do not build tooling that frontier models or existing products will soon make
  redundant.
- Prefer small things that launch fast and can be thrown away over platforms.
- No ballast: every feature must serve the actual workflow.

### Security and privacy
- Keep secrets in macOS Keychain or environment variables. Never in the repo,
  logs or output.

### Determinism and AI
- Do not use an LLM where an algorithm can do the job. Optimisation and
  calculation must be deterministic; a random seed is opt-in only.
- Use LLMs for recognition, extraction and drafting. Run them as batch jobs on
  local models when quality allows.
- Check sources and figures produced by a model before they ship.

### Data integrity
- Mark rounded or incomplete values as such. Do not combine metrics that are not
  comparable.

### Interfaces and workflow
- Optimise for the iteration loop: adjust, export, inspect, adjust again.
- Expose tuning values as settings instead of hard-coding them.
- Output editable, native formats that go back into the user's tool, not only a
  finished render.
- Prefer CLI tools and scheduled jobs (cron, launchd) for operations, scripts
  and helpers. This does not limit the product: some apps are GUI apps.

### Language and stack
- Use memory-safe languages.
- Choose languages, frameworks and structure that an LLM can read easily:
  explicit code, conventional layout, little hidden magic.
- Prefer what is easy to validate by machine: types, schemas, linters, fast
  tests.

### Dependencies
- Add development dependencies freely.
- Runtime dependencies stay zero outside the Python standard library (with
  `matplotlib` optional for `--png` and Node for Max shipped with Live). Any
  exception must be justified in the pull request.

### Testing and review
- Test everything. A change without tests is not done.
- Deliver changes as pull requests by default. Bug fixes and critical security
  fixes may be pushed directly to main when tests pass and a regression test is
  included. Features, refactors and runtime dependencies always go through a PR.
- Write code comments, docs and commit messages mostly in English.

### Licences and third-party material
- Check licences and terms of use before building on someone else's data or file
  format.

### Working with Olli
- He is technically deep in networking, software and hardware. Skip the basics.
- He is a one-person company with no backup. Choose boring, documented
  solutions he can repair alone.
- Do the work end to end. Do not hand him commands to copy and paste if you can
  run them.
- State problems and disagreement directly.

### Commands
No install or deploy step: the package uses the Python standard library only
(`matplotlib` is optional for `--png`), and tests add the repo root to
`sys.path`. CI (`.github/workflows/tests.yml`) runs lint, the test matrix on
Python 3.10–3.12, and the device build.

```
python3 scripts/verify_branch.py        # guardrails + ruff + eslint + full suite
python3 -m unittest discover -s tests   # full suite (~35s)
ruff check .                            # Python lint (CI pins ruff==0.17.8)
npx eslint@10.17.0 device               # Max for Live JS lint
python3 device/make_device.py           # rebuild and verify Humppa*.maxpat/.amxd
python3 bench/bench.py                  # timing benchmark
```

### Permissions
**Go ahead without asking** when the action stays inside the repo and can be
undone with git: edit, test, build, branch, commit, open a PR.

**Ask first** when the action does any of these:
- cannot be undone
- reaches other people (email, publishing, releases)
- costs money
- changes production, DNS or a live database
- writes outside the repo
- changes the state of physical hardware
- reads or changes secrets or signing keys

"Boundaries in this repo" overrides this list. If a case is still unclear, ask
once. Then add the answer there as a rule, so it is never asked again.

### Boundaries in this repo
- **Allowed**: edit files inside this repo; run `unittest` (including
  `tests/fake_live.py` on loopback ports 11000/11001 when Live is not running),
  `ruff`, `eslint`, `device/make_device.py`, `bench/bench.py`; write temporary
  MIDI/PNG/tab outputs inside the repo or `/tmp`; branch, commit, and open PRs
  on `origin`.
- **Ask first**: connect to a running Ableton Live session over AbletonOSC
  (`127.0.0.1:11000/11001` or a remote host); copy/install devices or scripts
  into `~/Music/Ableton/User Library/`; modify user config in `~/.humppa/`
  (`drummaps/`, `profiles/`); call a local LLM endpoint (`127.0.0.1:5801` or
  `--endpoint`) or invoke external repos via `HumppaEverything` (`ableton`,
  `imagine-music`); push directly to `main`, create tags/releases, or modify
  `.github/workflows/tests.yml`.
- **Never**: commit secrets, API keys, or personal Ableton sets/audio files;
  overwrite occupied Live clip slots (`--overwrite`) without explicit
  confirmation; claim `.amxd` devices have been verified in a real Live or Max
  session; change musical output in a pure performance commit without proving
  byte-identical MIDI.

## Agent Guardrails Principles

1. **Mechanical gates beat prose rules.** Enforce non-negotiable rules in
   `scripts/verify_branch.py`, wired into `.githooks/pre-commit` (`--quick --staged`),
   agent verification (full mode before opening a PR), and CI (`--quick --all`).
   Every rule has an explicit flag/env override — never silent bypasses.
2. **Separate specification from execution.** Keep architecture and ambiguity
   with a human or frontier model. Give implementation slices 1–3 named files,
   exact symbols and helpers to reuse, and an explicit **Do not touch** list.
3. **Red-first and no-stub testing.** Specify concrete positive and adversarial
   negative cases before editing. Block placeholder `test_*` functions (empty,
   `pass`, `...` unless skipped) and leftover debug output (`print()` outside
   CLI modules, `console.log()` in `device/`) mechanically.
4. **Protect `main` and release paths.** Block direct commits on `main`/`master`
   (allow detached `HEAD` for CI) and block unintended edits to `pyproject.toml`
   and `.github/workflows/tests.yml` without `--allow-release`. Merging stays
   human-approved.
5. **Hold a quantitative non-regression floor.** Run a fast smoke check on
   `demo_line()` (0 findings, expected note counts) and validate
   `bench/baseline.json` (skipping cleanly with `[skip]` when absent).
6. **Single source of truth for checks and task specs.** One verifier script
   (`scripts/verify_branch.py`) and one task template documented in
   `docs/guardrails-and-tasks.md`.
