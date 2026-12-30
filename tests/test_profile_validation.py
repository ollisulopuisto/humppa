"""A control profile is data a person writes by hand, so it is checked at the door."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import controls, techniques
from humppa.fretboard import Note

BPM = 96.0


def load_map(mapping, name="mine"):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "mine.json")
        with open(path, "w") as handle:
            json.dump({"name": name, "map": mapping}, handle)
        return controls.load(path)


class Numbers(unittest.TestCase):
    def test_a_hold_that_is_not_a_number_is_refused_when_the_file_is_read(self):
        # it used to load, and then raise a TypeError from inside the writer
        # where the command line could not catch it
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"type": "cc", "cc": 65, "hold": "soon"}]})
        self.assertIn("hold", str(caught.exception))

    def test_a_hold_of_true_is_not_one_beat(self):
        # bool is an int in Python, and `true` in JSON is not a length
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"type": "cc", "cc": 65, "hold": True}]})
        self.assertIn("hold", str(caught.exception))

    def test_a_negative_hold_is_refused(self):
        # a hold of -5 puts the control off at beat -4, which moves every later
        # event in the file: a wrong file that exits zero
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"type": "cc", "cc": 65, "hold": -5}]})
        self.assertIn("hold", str(caught.exception))

    def test_a_negative_length_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"type": "note", "pitch": 24, "length": -1}]})
        self.assertIn("length", str(caught.exception))

    def test_a_zero_hold_is_allowed(self):
        profile = load_map({"slide": [{"type": "cc", "cc": 65, "hold": 0}]})
        self.assertEqual(profile.map["slide"][0]["hold"], 0)


class Writer(unittest.TestCase):
    def test_the_writer_refuses_a_control_before_the_piece(self):
        # the profile check is the first line of defence; this is the second,
        # for anything that builds a track by hand
        from humppa import smf
        track = smf.Track(name="Bass", channel=0)
        track.notes.append(smf.RawNote(45, 0.0, 1.0, 100))
        track.controls.append((-4.0, bytes([0xB0, 65, 0])))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bad.mid")
            with self.assertRaises(ValueError) as caught:
                smf.write(path, smf.MidiFile(tracks=[track]))
        self.assertIn("-4", str(caught.exception))

    def test_a_control_after_the_last_note_is_still_written(self):
        # the end of a slide can be after the note it belongs to, and that is
        # not an error
        from humppa import smf
        track = smf.Track(name="Bass", channel=0)
        track.notes.append(smf.RawNote(45, 0.0, 1.0, 100))
        track.controls.append((1.5, bytes([0xB0, 65, 0])))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ok.mid")
            smf.write(path, smf.MidiFile(tracks=[track]))
            with open(path, "rb") as handle:
                self.assertIn(bytes([0xB0, 65, 0]), handle.read())


class TopLevel(unittest.TestCase):
    def test_an_unknown_key_in_the_profile_says_so(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "mine.json")
            with open(path, "w") as handle:
                json.dump({"name": "mine", "mape": {"slide": []}}, handle)
            with self.assertRaises(ValueError) as caught:
                controls.load(path)
        message = str(caught.exception)
        self.assertIn("mape", message)
        self.assertIn("map", message)


class Spelling(unittest.TestCase):
    def test_a_typo_in_a_message_names_the_key_and_the_ones_that_work(self):
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"type": "cc", "cc": 65, "valu": 1}]})
        message = str(caught.exception)
        self.assertIn("valu", message)
        self.assertIn("value", message)

    def test_a_typo_in_a_technique_is_still_refused(self):
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"type": "cc", "cc": 65, "hold": 0}],
                      "accent": [{"type": "cc", "cc": 11, "hold": 0}],
                      "hamer": [{"type": "cc", "cc": 11, "hold": 0}]})
        self.assertIn("hamer", str(caught.exception))

    def test_a_message_with_no_type_says_what_the_types_are(self):
        with self.assertRaises(ValueError) as caught:
            load_map({"slide": [{"cc": 65}]})
        self.assertIn("cc", str(caught.exception))
        self.assertIn("note", str(caught.exception))


class Channels(unittest.TestCase):
    def test_a_channel_outside_midi_is_refused(self):
        profile = controls.load("modo-bass-2")
        pair = [Note(pitch=45, start=0.0, dur=1.0, string=0, fret=9),
                Note(pitch=43, start=0.75, dur=1.0, string=0, fret=7)]
        techniques_found = techniques.annotate(pair, BPM)
        for channel in (16, -1):
            with self.assertRaises(ValueError) as caught:
                profile.messages(techniques_found, channel)
            self.assertIn(str(channel), str(caught.exception))


class Accents(unittest.TestCase):
    def test_an_accent_is_only_named_for_a_part_that_has_a_hand(self):
        # the module says a part with no string and no fret gets nothing, and
        # an accent on a keyboard part contradicted that
        bare = [Note(pitch=60, start=0.0, dur=0.5, velocity=112)]
        self.assertEqual(techniques.annotate(bare, BPM), [])

    def test_a_loud_placed_note_is_still_accented(self):
        placed = [Note(pitch=45, start=0.0, dur=0.5, string=0, fret=5, position=5,
                       velocity=112)]
        self.assertEqual([t.kind for t in techniques.annotate(placed, BPM)], ["accent"])


if __name__ == "__main__":
    unittest.main()
