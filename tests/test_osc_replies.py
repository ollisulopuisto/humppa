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
