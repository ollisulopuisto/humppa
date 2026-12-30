"""The MIDI reader on files it did not write: it must refuse, not fall over.

The reader takes files from anywhere, so a malformed file is untrusted input.
Every case here must come back as a ValueError with something readable in it;
a struct.error, an IndexError or a ZeroDivisionError is the reader leaking its
own internals to whoever handed it the file.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, smf


def header(division=480, tracks=1, length=6):
    return (b"MThd" + length.to_bytes(4, "big") + (1).to_bytes(2, "big")
            + tracks.to_bytes(2, "big") + division.to_bytes(2, "big"))


def track(body, claimed=None):
    return b"MTrk" + (len(body) if claimed is None else claimed).to_bytes(4, "big") + body


NOTE = b"\x00\x90\x3c\x40\x60\x80\x3c\x40\x00\xff\x2f\x00"


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def read(self, data):
        path = os.path.join(self.dir, "bad.mid")
        with open(path, "wb") as handle:
            handle.write(data)
        return smf.read(path)

    def assert_refused(self, data, words=None):
        with self.assertRaises(ValueError) as caught:
            self.read(data)
        message = str(caught.exception)
        self.assertTrue(message, "a refusal has to say something")
        if words:
            self.assertIn(words, message.lower())

    def test_a_truncated_header_is_refused(self):
        for cut in (0, 4, 8, 12, 13):
            self.assert_refused(header()[:cut])

    def test_a_file_that_is_not_midi_at_all_is_refused(self):
        self.assert_refused(b"RIFF\x00\x00\x00\x00WAVEfmt ", "midi")

    def test_a_zero_time_division_is_refused(self):
        self.assert_refused(header(division=0) + track(NOTE), "division")

    def test_a_chunk_longer_than_the_file_is_refused(self):
        self.assert_refused(header() + track(NOTE, claimed=len(NOTE) + 50), "chunk")

    def test_a_truncated_chunk_header_is_refused(self):
        self.assert_refused(header() + b"MTrk\x00\x00", "chunk")

    def test_a_delta_time_that_runs_off_the_end_is_refused(self):
        self.assert_refused(header() + track(b"\xff\xff\xff"), "truncated")

    def test_a_truncated_event_is_refused(self):
        self.assert_refused(header() + track(b"\x00\x90\x3c"), "truncated")

    def test_an_absurdly_large_file_is_refused_before_it_is_read(self):
        """A file from anywhere can be a memory bomb; refuse it by its size."""
        path = os.path.join(self.dir, "huge.mid")
        with open(path, "wb") as handle:
            handle.write(header() + track(NOTE))
            handle.truncate(64 * 1024 * 1024)      # sparse, so it costs nothing
        with self.assertRaises(ValueError) as caught:
            smf.read(path)
        self.assertIn("bytes", str(caught.exception).lower())

    def test_a_good_file_still_reads(self):
        midi = self.read(header() + track(NOTE))
        self.assertEqual(len(midi.tracks), 1)
        self.assertEqual(midi.tracks[0].notes[0].pitch, 60)

    def test_the_command_line_refuses_a_bad_file_without_a_traceback(self):
        path = os.path.join(self.dir, "bad.mid")
        with open(path, "wb") as handle:
            handle.write(header(division=0) + track(NOTE))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["--in", path, "--out", os.path.join(self.dir, "o.mid"),
                             "--llm", "off"])
        self.assertEqual(code, 1, out.getvalue())
        text = out.getvalue().lower()
        self.assertIn("cannot read", text)
        self.assertNotIn("traceback", text)


if __name__ == "__main__":
    unittest.main()


class MetaEventTest(ReaderTest):
    def test_a_tempo_of_zero_is_refused_not_divided_by(self):
        """usec=0 means 60000000/0: a tempo nobody can play, and a crash."""
        body = b"\x00\xff\x51\x03\x00\x00\x00\x00\xff\x2f\x00"
        with self.assertRaises(ValueError) as caught:
            self.read(header() + track(body))
        self.assertIn("tempo", str(caught.exception).lower())

    def test_a_meta_event_with_nothing_after_it_is_refused(self):
        """A bare 0xFF at the end of a track has no type byte to read."""
        body = b"\x00\xff"
        with self.assertRaises(ValueError):
            self.read(header() + track(body))

    def test_a_meta_event_whose_length_runs_past_the_track_is_refused(self):
        body = b"\x00\xff\x51\x03\x07\xa1"
        with self.assertRaises(ValueError):
            self.read(header() + track(body))
