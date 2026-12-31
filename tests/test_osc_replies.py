"""The OSC client only believes the host it asked.

The reply socket listens on the reply port, and on a set with a remote
AbletonOSC it listens on every interface. Anything that can reach that port can
send a packet that looks like an answer, so a reply from an address we never
sent to is dropped rather than fed into the arrangement.
"""
import os
import socket
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import osc


def free_udp_port():
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]
    finally:
        probe.close()


class DecodeTest(unittest.TestCase):
    def test_a_packet_that_is_not_osc_is_refused_cleanly(self):
        """Anything can send to the reply port; none of it may raise internals."""
        import random
        random.seed(3)
        packets = [b"", b"/", b"/live", b"/live/song/get/tempo", b"\x00" * 8,
                   b"/live/song/get/tempo\x00,i\x00\x00\x00\x01"]
        packets += [bytes(random.randrange(256) for _ in range(random.randint(0, 64)))
                    for _ in range(200)]
        for data in packets:
            try:
                osc.decode(data)
            except osc.OscError:  # noqa: PERF203  one packet at a time on purpose
                pass
            except Exception as exc:
                self.fail(f"{data!r} raised {type(exc).__name__}: {exc}")

    def test_a_real_message_still_decodes(self):
        address, args = osc.decode(osc.encode("/live/clip/add/notes", 0, 1, 60, 0.0))
        self.assertEqual(address, "/live/clip/add/notes")
        self.assertEqual(args, [0, 1, 60, 0.0])

    def test_boolean_tags_decode_without_truncating(self):
        """AbletonOSC sends clip note mute flags as OSC T/F tags (0 bytes)."""
        import struct

        def pad(b):
            return b + b"\x00" * (4 - len(b) % 4)

        pkt = (pad(b"/live/clip/get/notes") + pad(b",iiifffFifffT")
               + struct.pack(">iiifffifff", 0, 0, 64, 0.0, 1.0, 100.0, 67, 1.0, 0.5, 90.0))
        addr, args = osc.decode(pkt)
        self.assertEqual(addr, "/live/clip/get/notes")
        self.assertEqual(len(args), 12)
        self.assertIs(args[6], False)
        self.assertIs(args[11], True)


class ReplySourceTest(unittest.TestCase):
    def test_a_reply_from_somewhere_else_is_ignored(self):
        reply_port = free_udp_port()
        # a host that is not us, so the client will only believe that address
        client = osc.Client(host="192.0.2.1", send_port=free_udp_port(),
                            reply_port=reply_port, timeout=0.6)
        try:
            forged = osc.encode("/live/song/get/tempo", 999.0)
            attacker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                # keep knocking: the listener is a thread and may not be in
                # recvfrom yet on the first send
                deadline = time.time() + 0.5
                while time.time() < deadline:
                    attacker.sendto(forged, ("127.0.0.1", reply_port))
                    time.sleep(0.02)
            finally:
                attacker.close()
            with self.assertRaises(osc.OscError):
                client.query("/live/song/get/tempo", timeout=0.4)
        finally:
            client.close()

    def test_a_reply_from_the_host_we_asked_is_used(self):
        reply_port = free_udp_port()
        client = osc.Client(host="127.0.0.1", send_port=free_udp_port(),
                            reply_port=reply_port, timeout=1.0)
        try:
            def answer():
                time.sleep(0.1)
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    sock.sendto(osc.encode("/live/song/get/tempo", 96.0),
                                ("127.0.0.1", reply_port))
                finally:
                    sock.close()
            threading.Thread(target=answer, daemon=True).start()
            self.assertEqual(client.query("/live/song/get/tempo", timeout=1.0), [96.0])
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()


class UnresolvableHostTest(unittest.TestCase):
    def test_a_host_that_cannot_be_resolved_is_refused_not_trusted(self):
        """With no address to check against, every reply would be believed."""
        port = free_udp_port()
        real = socket.gethostbyname

        def refuse(host):
            raise socket.gaierror("no such host")

        socket.gethostbyname = refuse
        try:
            with self.assertRaises(osc.OscError):
                osc.Client(host="live.example.invalid",
                              send_port=free_udp_port(), reply_port=port)
        finally:
            socket.gethostbyname = real

    def test_loopback_still_works_when_the_name_lookup_fails(self):
        """localhost needs no lookup: the loopback pair is what it means."""
        port = free_udp_port()
        real = socket.gethostbyname

        def refuse(host):
            raise socket.gaierror("no such host")

        socket.gethostbyname = refuse
        try:
            client = osc.Client(host="localhost", send_port=free_udp_port(),
                                   reply_port=port)
            client.close()
        finally:
            socket.gethostbyname = real


class QueryMatchingTest(unittest.TestCase):
    def test_query_ignores_stale_and_mismatched_index_replies(self):
        reply_port = free_udp_port()
        client = osc.Client(host="127.0.0.1", send_port=free_udp_port(),
                            reply_port=reply_port, timeout=1.0)
        try:
            # Stale reply sitting in the queue before query() runs
            client._replies.put(("/live/track/get/name", [0, "stale"]))

            def answer():
                time.sleep(0.05)
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    sock.sendto(osc.encode("/live/track/get/name", 0, "wrong-track"),
                                ("127.0.0.1", reply_port))
                    time.sleep(0.05)
                    sock.sendto(osc.encode("/live/track/get/name", 1, "right-track"),
                                ("127.0.0.1", reply_port))
                finally:
                    sock.close()

            threading.Thread(target=answer, daemon=True).start()
            self.assertEqual(client.query("/live/track/get/name", 1, timeout=1.0),
                             [1, "right-track"])
        finally:
            client.close()
