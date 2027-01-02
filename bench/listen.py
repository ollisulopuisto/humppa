"""Blind A/B listening bench over the twenty lines in bench/lines.py.

Each line is arranged by two versions of the code (the old one and the new one),
the order of the lines and which version is called A are shuffled, and the
notes are put into one HTML page that plays A and B in the browser with the
Web Audio API. Pressing A better, B better or tie records the choice.

    python3 bench/listen.py --old origin/main --new .
    python3 bench/listen.py --old origin/main --new . --serve --port 8000

`--old` and `--new` take either a folder or a git ref; a ref is exported with
`git archive` into a temporary folder and rendered by its own `humppa` package.
The page needs no libraries: the browser plays the notes directly. Served with
`--serve`, each choice is POSTed back and appended to `choices.json` in the
output folder; opened as a file, choices stay in the browser's localStorage and
can be downloaded as JSON.

    python3 bench/listen.py --line slow-ballad --line seven-eight-dance
"""
from __future__ import annotations

import argparse
import io
import json
import os
import random
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lines import LINES, BenchLine

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


RENDER_SCRIPT = r"""
import json
import sys
from humppa import band
from humppa import fretboard as fb

specs = json.load(sys.stdin)
out = {}
for spec in specs:
    notes = [fb.Note(pitch=n[0], start=n[1], dur=n[2], velocity=n[3])
             for n in spec["notes"]]
    played = band.arrange_band(
        notes, spec["bpm"], spec["bar_len"], spec["bars"],
        metre=tuple(spec["signature"]))
    out[spec["name"]] = {
        "line": spec["notes"],
        "parts": {
            role: [[n.pitch, n.start, n.dur, n.velocity]
                   for n in item.part.notes]
            for role, item in played.parts.items()
        },
    }
json.dump(out, sys.stdout)
"""


def line_spec(line: BenchLine) -> dict:
    """One bench line in plain JSON, so an old version can render it too."""
    return {
        "name": line.name,
        "bpm": line.bpm,
        "signature": list(line.signature),
        "bar_len": line.bar_len,
        "bars": line.bars,
        "notes": [[n.pitch, n.start, n.dur, n.velocity] for n in line.notes],
    }


def _extract_ref(spec: str, target: Path) -> Path:
    """Export a git ref into target and return it; folders are used as they are."""
    if Path(spec).is_dir():
        return Path(spec).resolve()
    archive = subprocess.run(   # noqa: S603  fixed git command, no shell
        ["git", "-C", str(ROOT), "archive", "--format=tar", spec],  # noqa: S607
        check=False, capture_output=True)
    if archive.returncode != 0:
        message = archive.stderr.decode("utf-8", "replace").strip()
        raise ValueError(f"{spec}: not a folder or git ref ({message})")
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        tar.extractall(target)   # noqa: S202  local repository's own archive
    return target.resolve()


def render_lines(root: Path, specs: list[dict]) -> dict:
    """Arrange every line with the humppa package found in root."""
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        part for part in (str(root), env.get("PYTHONPATH", "")) if part)
    result = subprocess.run(   # noqa: S603  fixed interpreter, no shell
        [sys.executable, "-c", RENDER_SCRIPT],
        input=json.dumps(specs), text=True, capture_output=True,
        cwd=str(root), env=env, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"rendering with {root} failed:\n{result.stderr.strip()}")
    return json.loads(result.stdout)


def shuffled_sessions(
    lines: list[BenchLine],
    old_data: dict,
    new_data: dict,
    seed: int,
) -> tuple[list[dict], list[dict]]:
    """Put lines in a shuffled order, hide which version is A, and return both."""
    rng = random.Random(seed)
    ordered = list(lines)
    rng.shuffle(ordered)
    sessions: list[dict] = []
    mapping: list[dict] = []
    for line in ordered:
        swap = rng.choice([False, True])
        a_role, b_role = ("new", "old") if swap else ("old", "new")
        first = new_data[line.name] if swap else old_data[line.name]
        second = old_data[line.name] if swap else new_data[line.name]
        sessions.append({
            "id": line.name,
            "name": line.name,
            "description": line.description,
            "tags": list(line.tags),
            "bpm": line.bpm,
            "signature": list(line.signature),
            "bar_len": line.bar_len,
            "bars": line.bars,
            "a": first,
            "b": second,
        })
        mapping.append({"line": line.name, "a": a_role, "b": b_role})
    return sessions, mapping


def render_versions(
    old_root: Path,
    new_root: Path,
    lines: list[BenchLine],
    seed: int,
) -> tuple[list[dict], list[dict]]:
    specs = [line_spec(line) for line in lines]
    old_data = render_lines(old_root, specs)
    new_data = (old_data if old_root.resolve() == new_root.resolve()
                else render_lines(new_root, specs))
    return shuffled_sessions(lines, old_data, new_data, seed)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>humppa listening bench</title>
<style>
  :root { color-scheme: light dark; }
  body { font: 16px/1.45 system-ui, sans-serif; max-width: 56rem;
         margin: 0 auto; padding: 1.5rem; }
  h1 { font-size: 1.4rem; margin: 0 0 .25rem; }
  .hint { opacity: .75; margin: 0 0 1rem; }
  .card { border: 1px solid #8885; border-radius: .5rem; padding: 1rem;
          margin: 1rem 0; }
  .card h2 { font-size: 1.1rem; margin: 0; }
  .meta { font-size: .85rem; opacity: .75; margin: .2rem 0 .8rem; }
  .row { display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; }
  button { font: inherit; padding: .4rem .8rem; border-radius: .35rem;
           border: 1px solid #8887; background: transparent; cursor: pointer; }
  button.playing { border-color: #2a8; background: #2a82; }
  button.chosen { font-weight: 700; border-color: #28a; background: #28a2; }
  .status { font-size: .85rem; opacity: .8; margin-left: .5rem; }
  .top { margin-bottom: 1rem; }
  input { font: inherit; padding: .3rem .5rem; }
</style>
</head>
<body>
<h1>humppa listening bench</h1>
<p class="hint">Blind A/B: the order and which version is A are shuffled.
Listen to both, then say which band you would rather hear. Choices are saved
to <code>choices.json</code> when this page is served by
<code>bench/listen.py --serve</code>, otherwise they stay in this browser.</p>
<div class="top">
  <label>Listener: <input id="listener" placeholder="your name"></label>
  <button onclick="downloadChoices()">download choices</button>
  <span id="saved" class="status"></span>
</div>
<main id="sessions"></main>
<script id="session-data" type="application/json">__DATA__</script>
<script>
const SESSIONS = JSON.parse(document.getElementById("session-data").textContent);
const STORE = "humppa-listen-choices";
let ctx = null;
let active = [];
let noise = null;

function savedLocal() {
  try { return JSON.parse(localStorage.getItem(STORE) || "{}"); }
  catch (e) { return {}; }
}
const listener = document.getElementById("listener");
listener.value = localStorage.getItem("humppa-listener") || "";
listener.addEventListener("input", () => localStorage.setItem("humppa-listener", listener.value));

function stopAll() {
  for (const node of active) {
    try { node.stop(); } catch (e) {}
  }
  active = [];
  document.querySelectorAll("button.playing").forEach(b => b.classList.remove("playing"));
}

function noiseBuffer(context) {
  if (!noise) {
    noise = context.createBuffer(1, context.sampleRate * 0.5, context.sampleRate);
    const data = noise.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  return noise;
}

function schedulePart(context, master, role, notes, t0, bpm) {
  const drums = role === "drums";
  const waves = {
    bass: "triangle", rhythm: "sawtooth", harmony: "triangle",
    strings: "sawtooth", brass: "sawtooth", percussion: "triangle",
    line: "sine", lead: "sine",
  };
  const levels = {
    bass: 0.20, rhythm: 0.10, harmony: 0.08, drums: 0.24,
    strings: 0.07, brass: 0.08, percussion: 0.10, line: 0.20, lead: 0.10,
  };
  const level = levels[role] ?? 0.09;
  for (const [pitch, start, dur, velocity] of notes) {
    const when = t0 + start * 60 / bpm;
    const length = Math.max(0.05, dur * 60 / bpm);
    const amp = Math.max(0.02, velocity / 127) * level;
    const gain = context.createGain();
    gain.connect(master);
    if (drums) {
      const source = context.createBufferSource();
      source.buffer = noiseBuffer(context);
      const filter = context.createBiquadFilter();
      if (pitch < 38) {
        filter.type = "lowpass";
        filter.frequency.value = 180;
      } else if (pitch < 42) {
        filter.type = "bandpass";
        filter.frequency.value = 1800;
      } else {
        filter.type = "highpass";
        filter.frequency.value = 6000;
      }
      source.connect(filter);
      filter.connect(gain);
      const decay = pitch < 38 ? 0.14 : pitch < 42 ? 0.12 : 0.05;
      gain.gain.setValueAtTime(0, when);
      gain.gain.linearRampToValueAtTime(amp, when + 0.004);
      gain.gain.exponentialRampToValueAtTime(0.0001, when + decay);
      source.start(when);
      source.stop(when + decay + 0.02);
      active.push(source);
      continue;
    }
    const osc = context.createOscillator();
    osc.type = waves[role] || "triangle";
    osc.frequency.value = 440 * Math.pow(2, (pitch - 69) / 12);
    osc.connect(gain);
    gain.gain.setValueAtTime(0, when);
    gain.gain.linearRampToValueAtTime(amp, when + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0001, when + length);
    osc.start(when);
    osc.stop(when + length + 0.03);
    active.push(osc);
  }
}

async function play(session, which, button) {
  stopAll();
  if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
  if (ctx.state === "suspended") await ctx.resume();
  const master = ctx.createGain();
  master.gain.value = 0.9;
  master.connect(ctx.destination);
  const t0 = ctx.currentTime + 0.07;
  const data = session[which];
  schedulePart(ctx, master, "line", data.line, t0, session.bpm);
  for (const [role, notes] of Object.entries(data.parts)) {
    schedulePart(ctx, master, role, notes, t0, session.bpm);
  }
  button.classList.add("playing");
  const beats = session.bars * session.bar_len;
  setTimeout(() => button.classList.remove("playing"),
             (beats * 60 / session.bpm + 0.4) * 1000);
}

function markChosen(id, choice, note) {
  document.querySelectorAll(`[data-choice-card="${id}"] button.choice`)
    .forEach(b => b.classList.toggle("chosen", b.dataset.choice === choice));
  document.getElementById("saved").textContent = `${id}: ${choice} (${note})`;
}

async function choose(session, choice) {
  const payload = {
    line: session.id,
    choice: choice,
    listener: listener.value.trim() || "anonymous",
  };
  let note = "stored locally";
  if (location.protocol !== "file:") {
    try {
      const response = await fetch("choice", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(payload),
      });
      if (response.ok) note = "recorded";
    } catch (e) {}
  }
  const all = savedLocal();
  all[session.id] = {...payload, at: new Date().toISOString()};
  localStorage.setItem(STORE, JSON.stringify(all));
  markChosen(session.id, choice, note);
}

function downloadChoices() {
  const blob = new Blob([JSON.stringify(savedLocal(), null, 2)],
                        {type: "application/json"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "choices.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function build() {
  const main = document.getElementById("sessions");
  for (const session of SESSIONS) {
    const card = document.createElement("section");
    card.className = "card";
    card.dataset.choiceCard = session.id;
    const meta = `${session.bpm} bpm, ${session.signature[0]}/${session.signature[1]}, `
      + `${session.bars} bars — ${session.tags.join(", ")}`;
    card.innerHTML = `<h2></h2><div class="meta"></div>
      <div class="row">
        <button class="play-a">Play A</button>
        <button class="play-b">Play B</button>
        <button class="choice" data-choice="a">A better</button>
        <button class="choice" data-choice="b">B better</button>
        <button class="choice" data-choice="tie">tie</button>
        <span class="status"></span>
      </div>`;
    card.querySelector("h2").textContent = session.name;
    card.querySelector(".meta").textContent = meta;
    const playA = card.querySelector(".play-a");
    const playB = card.querySelector(".play-b");
    playA.addEventListener("click", () => play(session, "a", playA));
    playB.addEventListener("click", () => play(session, "b", playB));
    card.querySelectorAll("button.choice").forEach(button => {
      button.addEventListener("click", () => choose(session, button.dataset.choice));
    });
    main.appendChild(card);
  }
  const local = savedLocal();
  for (const [id, choice] of Object.entries(local)) {
    if (choice && choice.choice) markChosen(id, choice.choice, "from earlier");
  }
}
document.addEventListener("input", event => {
  if (event.target.id === "listener") stopAll();
});
build();
</script>
</body>
</html>
"""


def build_page(sessions: list[dict]) -> str:
    data = json.dumps(sessions, separators=(",", ":")).replace("</", "<\\/")
    return PAGE.replace("__DATA__", data)


def record_choice(out_dir: Path, payload: dict) -> dict:
    """Resolve a page's A/B choice to old/new and append it to choices.json."""
    choice = payload.get("choice")
    line = payload.get("line")
    if choice not in ("a", "b", "tie") or not isinstance(line, str):
        raise ValueError("choice must be a, b or tie and line must be a string")
    manifest = json.loads((Path(out_dir) / "manifest.json").read_text())
    order = {row["line"]: row for row in manifest["order"]}
    if line not in order:
        raise ValueError(f"unknown line: {line}")
    version = "tie" if choice == "tie" else order[line][choice]
    record = {
        "line": line,
        "version": version,
        "choice": choice,
        "listener": str(payload.get("listener") or "anonymous"),
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    path = Path(out_dir) / "choices.json"
    try:
        choices = json.loads(path.read_text())
    except (OSError, ValueError):
        choices = []
    choices.append(record)
    path.write_text(json.dumps(choices, indent=2) + "\n")
    return record


class BenchServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], out_dir: Path):
        self.out_dir = Path(out_dir)
        self.choices_lock = threading.Lock()
        super().__init__(address, BenchHandler)


class BenchHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        out = self.server.out_dir
        if path == "/choices":
            try:
                body = (out / "choices.json").read_bytes()
            except OSError:
                body = b"[]"
            self._send(200, body, "application/json")
            return
        name = "index.html" if path in ("/", "/index.html") else path.lstrip("/")
        target = (out / name).resolve()
        if not target.is_file() or out.resolve() not in target.parents:
            self._send(404, b"not found", "text/plain")
            return
        content_type = ("application/json" if name.endswith(".json")
                        else "text/html; charset=utf-8")
        self._send(200, target.read_bytes(), content_type)

    def do_POST(self) -> None:
        if self.path != "/choice":
            self._send(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            with self.server.choices_lock:
                record = record_choice(self.server.out_dir, payload)
        except (ValueError, OSError) as exc:
            self._send(400, json.dumps({"ok": False, "error": str(exc)}).encode(),
                       "application/json")
            return
        self._send(200, json.dumps({"ok": True, "record": record}).encode(),
                   "application/json")

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("listen: " + (fmt % args) + "\n")


def write_session(
    out_dir: Path,
    specs_old: str,
    specs_new: str,
    sessions: list[dict],
    mapping: list[dict],
    seed: int,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"old": specs_old, "new": specs_new, "seed": seed, "order": mapping}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (out_dir / "index.html").write_text(build_page(sessions))


def serve(out_dir: Path, port: int = 8000) -> None:
    server = BenchServer(("127.0.0.1", port), out_dir)
    actual = server.server_address[1]
    print(f"serving {out_dir} at http://127.0.0.1:{actual}/ (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="render bench lines in two versions for a blind A/B listen")
    parser.add_argument("--old", default="origin/main",
                        help="folder or git ref for version A (default origin/main)")
    parser.add_argument("--new", default=".",
                        help="folder or git ref for version B (default current tree)")
    parser.add_argument("--out", default=str(HERE / "listen-out"),
                        help="folder for index.html, manifest.json and choices.json")
    parser.add_argument("--seed", type=int, default=7,
                        help="shuffle seed; the same seed gives the same page")
    parser.add_argument("--line", action="append", default=None,
                        help="only this line (repeatable; default all twenty)")
    parser.add_argument("--serve", action="store_true",
                        help="serve the page and record choices in choices.json")
    parser.add_argument("--port", type=int, default=8000,
                        help="port for --serve (default 8000)")
    args = parser.parse_args(argv)

    if args.line:
        known = {line.name for line in LINES}
        unknown = [name for name in args.line if name not in known]
        if unknown:
            print("unknown line(s): " + ", ".join(unknown))
            return 2
        selected = [line for line in LINES if line.name in set(args.line)]
    else:
        selected = list(LINES)

    try:
        with tempfile.TemporaryDirectory(prefix="humppa-listen-") as scratch:
            base = Path(scratch)
            old_root = _extract_ref(args.old, base / "old")
            new_root = _extract_ref(args.new, base / "new")
            sessions, mapping = render_versions(old_root, new_root, selected, args.seed)
    except (ValueError, RuntimeError) as exc:
        print(f"listen: {exc}")
        return 1

    out_dir = Path(args.out)
    write_session(out_dir, args.old, args.new, sessions, mapping, args.seed)
    page = out_dir / "index.html"
    print(f"rendered {len(selected)} lines -> {page}")
    if args.serve:
        serve(out_dir, args.port)
    else:
        print(f"open {page.resolve().as_uri()} or run with --serve to record choices")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
