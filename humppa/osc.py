"""A small OSC client, enough for AbletonOSC. Standard library only."""
from __future__ import annotations

import contextlib
import queue
import socket
import struct
import threading
import time


def _pad(data: bytes) -> bytes:
    return data + b"\x00" * (4 - len(data) % 4)


def encode(address: str, *args) -> bytes:
    tags = ","
    payload = b""
    for arg in args:
        if isinstance(arg, bool):
            tags += "i"
            payload += struct.pack(">i", int(arg))
        elif isinstance(arg, int):
            tags += "i"
            payload += struct.pack(">i", arg)
        elif isinstance(arg, float):
            tags += "f"
            payload += struct.pack(">f", arg)
        elif isinstance(arg, str):
            tags += "s"
            payload += _pad(arg.encode("utf-8"))
        elif arg is None:
            tags += "N"
        else:
            raise TypeError(f"cannot send {type(arg).__name__} over OSC")
    return _pad(address.encode("utf-8")) + _pad(tags.encode("utf-8")) + payload


# Questions sent in one go: enough for a set of fifty tracks to take one tick.
BATCH = 256
# The same for answers that can fill a datagram. Sixty-four of the largest fit
# the socket's 786 kB buffer whole; 256 of them lost one in 3 bursts of 20.
BIG_ANSWERS = 64
# How long to wait for an answer that may not come once the others have: they
# are all sent in the same tick, so a silence after them is an answer too.
GRACE = 0.25


class OscError(RuntimeError):
    pass


def decode(data: bytes) -> tuple[str, list]:
    """Read one OSC message. Anything else is an OscError, not a ValueError.

    The reply socket takes packets from the network, so a malformed one is
    ordinary input rather than a bug in the caller.
    """
    try:
        return _decode(data)
    except (ValueError, IndexError, struct.error) as exc:
        raise OscError(f"not an OSC message ({exc})") from None


def _decode(data: bytes) -> tuple[str, list]:
    def read_string(offset):
        end = data.index(b"\x00", offset)
        text = data[offset:end].decode("utf-8", "replace")
        offset = end + 1
        while offset % 4:
            offset += 1
        return text, offset

    address, offset = read_string(0)
    tags, offset = read_string(offset)
    args: list = []
    for tag in tags[1:]:
        if tag == "i":
            args.append(struct.unpack(">i", data[offset:offset + 4])[0])
            offset += 4
        elif tag == "f":
            args.append(round(struct.unpack(">f", data[offset:offset + 4])[0], 6))
            offset += 4
        elif tag == "s":
            text, offset = read_string(offset)
            args.append(text)
        elif tag == "d":
            args.append(struct.unpack(">d", data[offset:offset + 8])[0])
            offset += 8
        elif tag == "T":
            args.append(True)
        elif tag == "F":
            args.append(False)
        elif tag == "N":
            args.append(None)      # AbletonOSC's word for an empty clip slot
        else:
            break
    return address, args


class Client:
    """One socket for asking Live things and hearing it answer."""

    def __init__(self, host: str = "127.0.0.1", send_port: int = 11000,
                 reply_port: int = 11001, timeout: float = 2.0):
        self.host = host
        self.send_port = send_port
        self.timeout = timeout
        # The reply socket is open to anything that can reach the port, so only
        # packets from the address we asked are believed. A set with a remote
        # AbletonOSC binds every interface, and anything on the network could
        # otherwise answer for it.
        if host in ("127.0.0.1", "localhost"):
            # the loopback pair is what localhost means, and needs no lookup
            self._allowed = {"127.0.0.1", "::1"}
        else:
            try:
                self._allowed = {socket.gethostbyname(host)}
            except OSError as exc:
                # no address to check a reply against means every packet on the
                # reply port would be believed, so the client does not exist
                raise OscError(
                    f"cannot resolve {host!r}, so there is no way to tell its "
                    f"replies from anyone else's ({exc})") from exc
        self._replies: queue.Queue = queue.Queue()
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # a remote AbletonOSC answers on the network interface, not loopback
            anywhere = host not in ("127.0.0.1", "localhost")
            self._socket.bind(("0.0.0.0" if anywhere else "127.0.0.1",  # noqa: S104
                               reply_port))
            self._socket.settimeout(0.2)
        except OSError as exc:
            raise OscError(
                f"cannot listen for Live's replies on port {reply_port} ({exc}). "
                f"Is another tool using it?") from exc
        self._running = True
        self._thread = threading.Thread(target=self._listen)
        self._thread.daemon = True
        self._thread.start()

    def _listen(self):
        while self._running:
            try:
                data, address = self._socket.recvfrom(65535)
            except TimeoutError:
                continue
            except OSError:
                break
            if address[0] not in self._allowed:
                continue
            # a packet that does not decode is not worth stopping the listener
            # for: whatever is on the port can send anything it likes
            try:
                self._replies.put(decode(data))
            except Exception:      # noqa: S112  one bad packet, not a dead listener
                continue

    def send(self, address: str, *args) -> None:
        self._socket.sendto(encode(address, *args), (self.host, self.send_port))

    def query(self, address: str, *args, timeout: float | None = None) -> list:
        """Ask, and wait for the reply carrying the same address and prefix."""
        return self.ask([(address, *args)], timeout)[0]

    def ask(self, questions: list[tuple], timeout: float | None = None,
            echo: int | None = None, optional: tuple[str, ...] = (),
            batch: int = BATCH) -> list[list | None]:
        """Ask several things at once; the answers come back in the order asked.

        AbletonOSC reads its socket once per 100 ms tick and answers everything
        it finds there, so questions sent together cost one tick between them
        and questions asked in turn cost one each.

        A reply opens with the arguments it answers, or the first `echo` of
        them. An `optional` address may stay silent, and its answer is None.
        """
        answers: list[list | None] = []
        for first in range(0, len(questions), batch):
            answers.extend(self._ask(questions[first:first + batch],
                                     self.timeout if timeout is None else timeout,
                                     echo, optional))
        return answers

    def _ask(self, questions: list[tuple], timeout: float, echo: int | None,
             optional: tuple[str, ...]) -> list[list | None]:
        # Drain stale replies sitting in the queue before issuing new questions.
        while True:
            try:
                self._replies.get_nowait()
            except queue.Empty:   # noqa: PERF203  the queue ends when it is empty
                break
        waiting = dict(enumerate(questions))
        needed = {index for index, (address, *_) in waiting.items() if address not in optional}
        answers: list[list | None] = [None] * len(questions)
        for address, *args in questions:
            self.send(address, *args)
        heard = time.monotonic()
        while waiting:
            patience = timeout if needed else min(timeout, GRACE)
            left = heard + patience - time.monotonic()
            try:
                address, reply = self._replies.get(timeout=max(0.0, left))
            except queue.Empty:
                break
            for index, (asked, *args) in waiting.items():
                opening = args[:echo]
                if asked == address and reply[:len(opening)] == opening:
                    answers[index] = reply
                    del waiting[index]
                    needed.discard(index)
                    # silence is what ends the wait, not the size of the set
                    heard = time.monotonic()
                    break
        if needed:
            address = questions[min(needed)][0]
            raise OscError(f"Live did not answer {address} within {timeout:g}s. "
                           f"Is AbletonOSC installed and set as a Control Surface?")
        return answers

    def close(self):
        self._running = False
        with contextlib.suppress(Exception):
            self._socket.close()
