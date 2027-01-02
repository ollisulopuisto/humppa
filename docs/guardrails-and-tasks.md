# Guardrails and Task Specs

One verifier script (`scripts/verify_branch.py`) enforces the repo's
non-negotiable checks across the pre-commit hook, agent runs, and CI.

## Modes

```sh
python3 scripts/verify_branch.py --install-hook    # once per clone
python3 scripts/verify_branch.py --quick --staged  # .githooks/pre-commit (<1s)
python3 scripts/verify_branch.py --quick --all     # repo-wide hygiene + demo smoke
python3 scripts/verify_branch.py                   # full mode: hygiene + ruff + eslint + unittest
```

## Explicit Overrides

Every rule fails loudly unless explicitly overridden:

| Rule | CLI flag | Env var |
| --- | --- | --- |
| Protected branch (`main`/`master`) | `--allow-main` | `HUMPPA_ALLOW_MAIN=1` |
| Protected files (`pyproject.toml`, `.github/workflows/tests.yml`) | `--allow-release` | `HUMPPA_ALLOW_RELEASE=1` |
| Bare `print()` in `humppa/` (non-CLI) or `console.log()` in `device/` | `--allow-debug` | `HUMPPA_ALLOW_DEBUG=1` |
| Empty / `pass` / `...` `test_*` functions | `--allow-stubs` | `HUMPPA_ALLOW_STUBS=1` |

`HEAD` (detached) and missing `.git` (CI tarball) are allowed automatically for
the branch check. When `bench/baseline.json` is absent, the baseline check logs
`[skip] bench/baseline.json not found` instead of failing.

## CI Snippet (`.github/workflows/tests.yml`)

Add directly after `lint the device` in the `lint` job:

```yaml
      - name: guardrails hygiene
        run: python scripts/verify_branch.py --quick --all --allow-main --allow-release
```

## Task Spec Example

- **Goal:** Keep `humppa/section.py` from writing cello notes below A2 when the bass is already playing below A2.
- **Branch:** `fix/cello-mud-floor` off `origin/main`
- **Files to touch:** `humppa/section.py` (`_pick`), `tests/test_string_section.py`
- **Reuse:** `space.sounding(start, dur)` and `collisions.check` (do not duplicate the mud threshold scan)
- **Acceptance tests:**
  - Positive: bass attacking E2 (40) during a cello bar produces cello notes `>= 45` (A2) with 0 `mud` findings.
  - Adversarial clean: when no bass sounds below A2, cello stays in its normal register below `CELLO_TOP`.
- **Do not touch:** `main`, `pyproject.toml`, `.github/workflows/tests.yml`, `ROADMAP.md`, `TODO.md`, unrelated modules, dependencies
- **Verify:** `python3 scripts/verify_branch.py`
