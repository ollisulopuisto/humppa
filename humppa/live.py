"""Talk to the Humppa running inside Ableton Live."""
from __future__ import annotations

import json
import os
import socket

DEFAULT_PORT = int(os.environ.get("BAND_ARRANGER_PORT", "9321"))


class LiveNotRunning(RuntimeError):
    pass


def send(payload: dict, host: str = "127.0.0.1", port: int = DEFAULT_PORT,
         timeout: float = 120.0) -> dict:
    try:
        connection = socket.create_connection((host, port), timeout=10.0)
    except OSError as exc:
        raise LiveNotRunning(
            f"nothing answering on {host}:{port}. In Live: Preferences, Link/Tempo/MIDI, "
            f"set a Control Surface to Humppa. ({exc})") from exc
    with connection:
        connection.settimeout(timeout)
        connection.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        buffer = b""
        while not buffer.endswith(b"\n"):
            chunk = connection.recv(65536)
            if not chunk:
                break
            buffer += chunk
    if not buffer.strip():
        raise LiveNotRunning("the script closed the connection without answering; "
                             "see ~/Music/Ableton/humppa.log")
    return json.loads(buffer.decode("utf-8"))
