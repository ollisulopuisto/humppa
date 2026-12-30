"""The arranger's mouth: a local model choosing between prepared options."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request

SYSTEM = ("You are the arranger for a rock band session. You never invent notes "
          "or parts: you choose one option from the list you are given. Answer "
          "with JSON only, no prose: {\"pick\": \"<option id>\", \"why\": \"<max 12 words>\"}")


class Model:
    def __init__(self, endpoint: str = "http://127.0.0.1:5801", model: str | None = None,
                 temperature: float = 0.4, timeout: float = 30.0, enabled: bool = True):
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.enabled = enabled
        self.available = enabled
        self.calls = 0
        self.failures: list[str] = []

    def _post(self, path: str, payload: dict | None = None):
        url = f"{self.endpoint}{path}"
        # the endpoint comes from the user's own settings, and only http(s) is
        # something this program knows how to talk to
        if urllib.parse.urlparse(url).scheme not in ("http", "https"):
            raise ValueError(f"{url} is not an http address")
        data = None if payload is None else json.dumps(payload).encode()
        request = urllib.request.Request(   # noqa: S310  scheme checked above
            url, data=data,
            headers={"Content-Type": "application/json"},
            method="POST" if payload is not None else "GET")
        with urllib.request.urlopen(   # noqa: S310  the scheme is checked above
                request, timeout=self.timeout) as response:
            return json.loads(response.read().decode())

    def discover(self) -> str | None:
        try:
            data = self._post("/v1/models")
            items = data.get("data") or data.get("models") or []
            if items:
                self.model = items[0].get("id") or items[0].get("name")
        except Exception as exc:
            self.failures.append(f"discovery failed: {exc}")
            self.available = False
        return self.model

    def pick(self, kind: str, context: dict, options: list[str]) -> tuple[str, str] | None:
        if not self.available:
            return None
        if not self.model:
            self.discover()
            if not self.model:
                return None
        prompt = _render(kind, context, options)
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": 120,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt}],
        }
        try:
            data = self._post("/v1/chat/completions", payload)
            self.calls += 1
        except Exception as exc:
            self.failures.append(f"{kind}: {exc}")
            self.available = False
            return None
        text = ""
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            self.failures.append(f"{kind}: unreadable reply")
            return None
        return _parse(text, options)


def _render(kind: str, context: dict, options: list[str]) -> str:
    if kind == "flourish":
        holding = "; ".join(context["holding"])
        lines = [
            f"Song section {context['section']}, bar {context['bar']}, beat {context['beat']}.",
            f"Chord {context['chord']}, next bar {context['next']}.",
            f"The bass hand is at position {context['position']} and is holding {holding}.",
            f"Free fingers: {', '.join(str(f) for f in context['free'])}.",
            "Choose one short note to play over the held note, or rest to leave space.",
            "Every option below is already playable; do not suggest anything else.",
            "",
        ] + context["options"] + ["", "Pick one id, or rest."]
        return "\n".join(lines)
    if kind == "chord":
        lines = [
            f"Key {context['key']}. Section {context['section']}, bar {context['bar']}.",
            f"Melody in this bar: {context['melody']}.",
            f"Previous bar was {context['previous']}.",
            "Which chord should carry this bar?",
            "",
        ] + [f"{i + 1}: {name}" for i, name in enumerate(context["options"])] + \
            ["", "Pick one number."]
        return "\n".join(lines)
    if kind == "driver":
        lines = [
            f"Section {context['section']}, bars {context['bars']}, energy {context['energy']}.",
            f"The sung line sits {context['line_range']}.",
            "Who drives the rhythm in this section, and who holds texture?",
            "",
            "1: guitar drives, keys hold pads",
            "2: keys drive, guitar accents",
            "", "Pick one number.",
        ]
        return "\n".join(lines)
    return "\n".join(context.get("options", []))


def _parse(text: str, options: list[str]) -> tuple[str, str] | None:
    match = re.search(r"\{.*\}", text, re.S)
    if match:
        try:
            data = json.loads(match.group(0))
            pick = str(data.get("pick", "")).strip().strip('"')
            why = str(data.get("why", "")).strip()
            if pick in options:
                return pick, why
            if pick.isdigit() and pick in options:
                return pick, why
        except json.JSONDecodeError:
            pass
    for option in options:
        if re.search(rf'\b{re.escape(option)}\b', text):
            return option, ""
    return None
