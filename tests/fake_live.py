"""A stand-in for AbletonOSC: enough of the OSC surface to test against."""
import select
import socket
import threading
import time

from humppa import osc

MAX_DATAGRAM = 9216


def free_udp_port() -> int:
    """A port nothing is listening on, for tests that do not need a fixed one."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]
    finally:
        probe.close()


def wait_for_notes(live, track, slot=0, at_least=1, seconds=3.0):
    """Wait until the clip is there *and* has its notes in it.

    A clip is created by one message and filled by the ones after it, so waiting
    for the slot alone reads an empty clip on a loaded machine: the clip is
    there before the notes are, and the count that follows is zero.
    """
    deadline = time.time() + seconds
    while time.time() < deadline:
        clip = live.tracks[track]["clips"].get(slot)
        if clip is not None and len(clip.get("notes", [])) >= at_least:
            return True
        time.sleep(0.02)
    return False


class FakeLive:
    def __init__(self, send_port, tempo=96.0, numerator=4, denominator=4):
        self.tempo = tempo
        self.numerator = numerator
        self.denominator = denominator
        # the set's scale, as Live reports it: a root note and a scale name
        self.root_note = 0
        self.scale_name = "Major"
        # [{"name": str, "clips": {slot: {"notes": [(p, s, d, v)], "length": float}}}]
        self.tracks = []
        self.writes = []
        self.scenes = 8
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", send_port))
        self._socket.settimeout(0.2)
        # A loaded machine creates the clip and then takes its time delivering
        # the notes that fill it. A test that wants that moment on purpose sets
        # this, so the race is a case rather than an accident.
        self.note_delay = 0.0
        self._delayed = False
        # AbletonOSC looks at its socket once per 100 ms tick and answers all it
        # finds there. A test about round trips sets this and counts `ticks`.
        self.tick = 0.0
        self.ticks = 0
        self._running = True
        self._thread = threading.Thread(target=self._serve)
        self._thread.daemon = True
        self._thread.start()

    def add_track(self, name, clips=None):
        self.tracks.append({"name": name, "clips": clips or {}})
        return len(self.tracks) - 1

    def stop(self):
        self._running = False
        self._socket.close()

    def _serve(self):
        draining = False
        while self._running:
            try:
                data, address = self._socket.recvfrom(65535)
            except TimeoutError:
                continue
            except OSError:
                break
            if self.tick and not draining:
                # this packet found the socket unwatched: it waits for the tick
                self.ticks += 1
                time.sleep(self.tick)
            try:
                message, args = osc.decode(data)
            except Exception:      # noqa: S112  a packet that does not decode
                continue
            reply = self._handle(message, list(args))
            if reply is not None:
                packet = osc.encode(message, *reply)
                # macOS will not send a longer datagram, so Live's answer is lost
                if len(packet) <= MAX_DATAGRAM:
                    self._socket.sendto(packet, address)
            # the tick lasts for as long as there is something already waiting
            try:
                draining = bool(select.select([self._socket], [], [], 0)[0])
            except (OSError, ValueError):      # stopped, and the socket is closed
                break

    def _handle(self, message, args):
        if message == "/live/song/get/tempo":
            return [self.tempo]
        if message == "/live/song/get/signature_numerator":
            return [self.numerator]
        if message == "/live/song/get/signature_denominator":
            return [self.denominator]
        if message == "/live/song/get/root_note":
            return [self.root_note]
        if message == "/live/song/get/scale_name":
            return [self.scale_name]
        if message == "/live/song/get/num_tracks":
            return [len(self.tracks)]
        if message == "/live/song/create_midi_track":
            index = int(args[0]) if args else -1
            track = {"name": f"MIDI {len(self.tracks) + 1}", "clips": {}}
            if index < 0 or index >= len(self.tracks):
                self.tracks.append(track)
            else:
                self.tracks.insert(index, track)
            self.writes.append((message, args))
            return None
        if message == "/live/track/get/name":
            return [args[0], self.tracks[args[0]]["name"]]
        if message == "/live/track/set/name":
            self.writes.append((message, args))
            self.tracks[args[0]]["name"] = args[1]
            return None
        if message == "/live/track/get/clips/name":
            track = self.tracks[args[0]]
            # what AbletonOSC sends: Nil for an empty slot, "" for an unnamed clip
            return [args[0]] + [track["clips"][slot].get("name", "")
                                if slot in track["clips"] else None
                                for slot in range(self.scenes)]
        if message == "/live/clip/get/notes":
            track = self.tracks[args[0]]
            clip = track["clips"].get(args[1], {"notes": []})
            if clip.get("audio"):
                return None       # Live raises on an audio clip, so nothing answers
            _, _, since, span = args[2:] or (0, 127, -8192, 16384)
            flat = []
            for pitch, start, dur, velocity in clip["notes"]:
                if not since <= start < since + span:
                    continue
                flat.extend([pitch, start, dur, velocity, 0])
            return [args[0], args[1], *flat]
        if message == "/live/track/get/has_midi_input":
            clips = self.tracks[args[0]]["clips"].values()
            return [args[0], not any(clip.get("audio") for clip in clips)]
        if message == "/live/track/get/clips/length":
            clips = self.tracks[args[0]]["clips"]
            return [args[0]] + [clips[slot].get("length", 4.0) if slot in clips else None
                                for slot in range(self.scenes)]
        if message == "/live/clip/get/length":
            track = self.tracks[args[0]]
            return [args[0], args[1], track["clips"].get(args[1], {}).get("length", 4.0)]
        if message == "/live/track/get/playing_slot_index":
            return [args[0], self.tracks[args[0]].get("playing", -1)]
        if message == "/live/song/create_scene":
            self.scenes += 1
            self.writes.append((message, args))
            return None
        if message == "/live/clip_slot/create_clip":
            if args[1] >= self.scenes:
                return None       # there is no such slot, and Live only logs it
            track = self.tracks[args[0]]
            track["clips"].setdefault(args[1], {"notes": [], "length": args[2],
                                                "name": ""})
            self.writes.append((message, args))
            return None
        if message == "/live/clip_slot/delete_clip":
            self.tracks[args[0]]["clips"].pop(args[1], None)
            self.writes.append((message, args))
            return None
        if message == "/live/clip/add/notes":
            if self.note_delay and not self._delayed:
                self._delayed = True
                time.sleep(self.note_delay)
            track = self.tracks[args[0]]
            clip = track["clips"].get(args[1])
            if clip is None:
                return None       # no clip to put them in: Live only logs it
            values = args[2:]
            for i in range(0, len(values) - 4, 5):
                clip["notes"].append(tuple(values[i:i + 4]))
            self.writes.append((message, args))
            return None
        if message == "/live/clip/set/name":
            clip = self.tracks[args[0]]["clips"].get(args[1])
            if clip is not None:
                clip["name"] = args[2]
            self.writes.append((message, args))
            return None
        if message == "/live/clip_slot/fire":
            self.writes.append((message, args))
            return None
        return None
