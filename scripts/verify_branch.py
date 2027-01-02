#!/usr/bin/env python3
# ruff: noqa: T201, S603, S607
"""Branch and repo hygiene verifier for humppa (stdlib only).

One executable gate shared by:
  - .githooks/pre-commit   (python3 scripts/verify_branch.py --quick --staged)
  - agent verification     (python3 scripts/verify_branch.py)
  - CI hygiene check       (python3 scripts/verify_branch.py --quick --all)

Every rule has an explicit, intentional escape hatch flag or HUMPPA_ALLOW_*
environment variable — never silent bypasses.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PROTECTED_BRANCHES = {"main", "master"}
PROTECTED_FILES = {"pyproject.toml", ".github/workflows/tests.yml"}
CLI_MODULES = {
    "humppa/__main__.py",
    "humppa/cli.py",
    "humppa/live_cli.py",
    "humppa/song_cli.py",
    "humppa/takes.py",
}
EXPECTED_DEMO_COUNTS = [63, 144, 120, 302]
SKIP_DECORATORS = {"skip", "skipIf", "skipUnless", "xfail"}
CONSOLE_LOG_RE = re.compile(r"\bconsole\.log\s*\(")


def _norm(path: str) -> str:
    norm = path.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return norm.lstrip("/")


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip() in {"1", "true", "TRUE", "yes", "YES"}


def check_branch(branch: str | None, *, allow_main: bool = False) -> list[str]:
    """Block direct commits/runs on protected branches (allow detached HEAD/None)."""
    if allow_main or branch is None or branch == "HEAD":
        return []
    if branch in PROTECTED_BRANCHES:
        return [
            (
                f"branch '{branch}' is protected; create a feat/* or fix/* branch "
                "(override: --allow-main or HUMPPA_ALLOW_MAIN=1)"
            )
        ]
    return []


def check_protected_files(
    paths: Iterable[str], *, allow_release: bool = False
) -> list[str]:
    """Block unintended edits to version/CI/release-triggering files."""
    if allow_release:
        return []
    errors: list[str] = []
    for raw in paths:
        rel = _norm(raw)
        if rel in PROTECTED_FILES:
            errors.append(
                f"{rel}: protected file modified "
                "(override: --allow-release or HUMPPA_ALLOW_RELEASE=1)"
            )
    return errors


def _has_skip_decorator(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in node.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        if isinstance(target, ast.Name) and target.id in SKIP_DECORATORS:
            return True
        if isinstance(target, ast.Attribute) and target.attr in SKIP_DECORATORS:
            return True
    return False


def _is_stub_body(stmts: list[ast.stmt]) -> bool:
    body = stmts
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    if not body:
        return True
    return all(
        isinstance(s, ast.Pass)
        or (
            isinstance(s, ast.Expr)
            and isinstance(s.value, ast.Constant)
            and s.value.value is Ellipsis
        )
        for s in body
    )


def check_stub_tests(rel_path: str, source: str) -> list[str]:
    """Reject placeholder test_* functions (empty, pass, or ...) unless skipped."""
    rel = _norm(rel_path)
    name = Path(rel).name
    if not (rel.startswith("tests/") and name.startswith("test_") and name.endswith(".py")):
        return []
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError as exc:
        return [f"{rel}:{exc.lineno}: syntax error: {exc.msg}"]
    errors: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not node.name.startswith("test_") or _has_skip_decorator(node):
            continue
        if _is_stub_body(node.body):
            errors.append(
                f"{rel}:{node.lineno}: placeholder test '{node.name}' "
                "(override: --allow-stubs or HUMPPA_ALLOW_STUBS=1)"
            )
    return errors


def check_debug_output(rel_path: str, source: str) -> list[str]:
    """Reject bare print() in library Python and console.log() in device JS."""
    rel = _norm(rel_path)
    errors: list[str] = []
    if rel.startswith("humppa/") and rel.endswith(".py") and rel not in CLI_MODULES:
        try:
            tree = ast.parse(source, filename=rel)
        except SyntaxError as exc:
            return [f"{rel}:{exc.lineno}: syntax error: {exc.msg}"]
        errors.extend(
            f"{rel}:{node.lineno}: bare print() in library module "
            "(override: --allow-debug or HUMPPA_ALLOW_DEBUG=1)"
            for node in ast.walk(tree)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"
            )
        )
    elif rel.startswith("device/") and rel.endswith(".js") and not rel.startswith("device/test/"):
        for lineno, line in enumerate(source.splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith(("//", "/*", "*")):
                continue
            if CONSOLE_LOG_RE.search(line):
                errors.append(
                    f"{rel}:{lineno}: console.log() in device script "
                    "(override: --allow-debug or HUMPPA_ALLOW_DEBUG=1)"
                )
    return errors


def check_demo_smoke(root: Path = ROOT) -> list[str]:
    """Fast quantitative non-regression floor on the demo band and bench baseline."""
    errors: list[str] = []
    root_str = str(root)
    bench_str = str(root / "bench")
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    if bench_str not in sys.path:
        sys.path.insert(0, bench_str)

    from humppa import arrange, band, cli
    from humppa import fretboard as fb

    raw = [
        fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
        for n in cli.demo_line().tracks[0].notes
    ]
    arranged = band.arrange_band(arrange.melody_of(raw), 96.0, 4.0, 16, humanise=0.0)
    counts = [len(arranged.notes(role)) for role in band.BAND]
    if counts != EXPECTED_DEMO_COUNTS:
        errors.append(
            f"demo smoke: note counts {counts} != expected {EXPECTED_DEMO_COUNTS}"
        )
    if arranged.findings:
        errors.append(
            f"demo smoke: expected 0 findings, got {len(arranged.findings)}"
        )

    baseline_path = root / "bench" / "baseline.json"
    if not baseline_path.exists():
        print("[skip] bench/baseline.json not found")
        return errors
    try:
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        metrics = baseline["main"]
        from lines import LINES

        expected = {line.name for line in LINES}
        missing = sorted(expected - set(metrics))
        if missing:
            errors.append(f"bench baseline missing lines: {', '.join(missing)}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"bench baseline invalid: {exc}")
    return errors


def run_hygiene(
    root: Path,
    *,
    files: list[str],
    branch: str | None,
    allow_main: bool = False,
    allow_release: bool = False,
    allow_debug: bool = False,
    allow_stubs: bool = False,
    read_source: Callable[[str], str | None] | None = None,
) -> list[str]:
    """Run all pure hygiene checks against the given file list and branch."""
    errors = check_branch(branch, allow_main=allow_main)
    errors.extend(check_protected_files(files, allow_release=allow_release))

    reader = read_source or (
        lambda rel: (root / rel).read_text(encoding="utf-8")
        if (root / rel).is_file()
        else None
    )
    for raw in files:
        rel = _norm(raw)
        if not rel.endswith((".py", ".js")):
            continue
        source = reader(rel)
        if source is None:
            continue
        if not allow_stubs:
            errors.extend(check_stub_tests(rel, source))
        if not allow_debug:
            errors.extend(check_debug_output(rel, source))
    return errors


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: PLW1510
        ["git", *args], cwd=root, capture_output=True, text=True
    )


def current_branch(root: Path) -> str | None:
    res = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if res.returncode != 0:
        return None
    return res.stdout.strip() or None


def staged_files(root: Path) -> list[str]:
    res = _git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR")
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def changed_files(root: Path) -> list[str]:
    res = _git(root, "diff", "--name-only", "--diff-filter=ACMR", "origin/main...HEAD")
    files = (
        [line.strip() for line in res.stdout.splitlines() if line.strip()]
        if res.returncode == 0
        else []
    )
    uncommitted = _git(root, "diff", "--name-only", "--diff-filter=ACMR", "HEAD")
    if uncommitted.returncode == 0:
        files.extend(
            line.strip() for line in uncommitted.stdout.splitlines() if line.strip()
        )
    return sorted(set(files))


def all_repo_files(root: Path) -> list[str]:
    """Enumerate Python/JS files from the filesystem (works without .git in CI)."""
    found = [p.relative_to(root).as_posix() for p in sorted((root / "humppa").rglob("*.py"))]
    found.extend(p.relative_to(root).as_posix() for p in sorted((root / "device").glob("*.js")))
    found.extend(p.relative_to(root).as_posix() for p in sorted((root / "tests").glob("test_*.py")))
    return found


def _read_staged(root: Path, rel: str) -> str | None:
    res = _git(root, "show", f":{rel}")
    if res.returncode == 0:
        return res.stdout
    target = root / rel
    return target.read_text(encoding="utf-8") if target.is_file() else None


def install_hook(root: Path) -> int:
    hook = root / ".githooks" / "pre-commit"
    if not hook.is_file():
        print(f"verify_branch: missing {hook}")
        return 1
    hook.chmod(0o755)
    res = _git(root, "config", "core.hooksPath", ".githooks")
    if res.returncode != 0:
        print(f"verify_branch: failed to set core.hooksPath: {res.stderr.strip()}")
        return 1
    print("verify_branch: installed .githooks/pre-commit (core.hooksPath=.githooks)")
    return 0


def ruff_command() -> list[str]:
    """Ruff as a module of this Python, or as the program on the PATH.

    With neither, the module form is returned anyway: running it fails, and a
    missing linter has to fail the check rather than skip it.
    """
    program = shutil.which("ruff")
    if importlib.util.find_spec("ruff") is None and program:
        return [program]
    return [sys.executable, "-m", "ruff"]


def _run_step(cmd: list[str], cwd: Path) -> int:
    print(f"verify_branch: running {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=cwd).returncode  # noqa: PLW1510


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify branch and repository guardrails.")
    parser.add_argument("--quick", action="store_true", help="hygiene + demo smoke only")
    parser.add_argument("--staged", action="store_true", help="check staged files")
    parser.add_argument("--all", action="store_true", help="check all repo source/test files")
    parser.add_argument("--install-hook", action="store_true", help="enable .githooks/pre-commit")
    parser.add_argument("--allow-main", action="store_true")
    parser.add_argument("--allow-release", action="store_true")
    parser.add_argument("--allow-debug", action="store_true")
    parser.add_argument("--allow-stubs", action="store_true")
    args = parser.parse_args(argv)

    if args.install_hook:
        return install_hook(ROOT)

    allow_main = args.allow_main or _env_flag("HUMPPA_ALLOW_MAIN")
    allow_release = args.allow_release or _env_flag("HUMPPA_ALLOW_RELEASE")
    allow_debug = args.allow_debug or _env_flag("HUMPPA_ALLOW_DEBUG")
    allow_stubs = args.allow_stubs or _env_flag("HUMPPA_ALLOW_STUBS")

    if args.all:
        files = all_repo_files(ROOT)
        reader = None
    elif args.staged:
        files = staged_files(ROOT)
        reader = lambda rel: _read_staged(ROOT, rel)  # noqa: E731
    else:
        files = changed_files(ROOT)
        reader = None

    branch = current_branch(ROOT)
    errors = run_hygiene(
        ROOT,
        files=files,
        branch=branch,
        allow_main=allow_main,
        allow_release=allow_release,
        allow_debug=allow_debug,
        allow_stubs=allow_stubs,
        read_source=reader,
    )
    errors.extend(check_demo_smoke(ROOT))
    if errors:
        for err in errors:
            print(f"FAIL: {err}")
        return 1

    if not args.quick:
        for cmd in (
            [*ruff_command(), "check", "."],
            ["npx", "eslint@10.17.0", "device"],
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        ):
            code = _run_step(cmd, ROOT)
            if code != 0:
                return code

    mode = "quick" if args.quick else "full"
    print(f"verify_branch: OK ({mode}, {len(files)} file(s) scanned)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
