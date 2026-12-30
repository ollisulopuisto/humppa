import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import cli, controls, smf, techniques
from humppa.fretboard import Note
from humppa.parts import Part

BPM = 96.0


def note(pitch, start, dur, string=0, fret=5, position=5, velocity=90):
    return Note(pitch=pitch, start=start, dur=dur, string=string, fret=fret,
                position=position, velocity=velocity)


def slide_pair():
    """Two notes on one string, the first still sounding: a slide, and nothing else."""
    return [note(45, 0.0, 1.0, string=0, fret=9), note(43, 0.75, 1.0, string=0, fret=7)]


def hammer_pair():
    return [note(45, 0.0, 0.5, string=0, fret=5), note(47, 0.5, 0.5, string=0, fret=7)]


class Defaults(unittest.TestCase):
    def test_the_shipped_default_emits_nothing(self):
        # a profile that does nothing is the default, so a plain MIDI file stays
        # a plain MIDI file and nothing has to be turned off to get one
        profile = controls.load("none")
        self.assertEqual(profile.messages(techniques.annotate(slide_pair(), BPM)), [])


class Messages(unittest.TestCase):
    def test_a_slide_turns_cc65_on_for_as_long_as_the_note_sounds(self):
        profile = controls.load("modo-bass-2")
        messages = profile.messages(techniques.annotate(slide_pair(), BPM))
        self.assertEqual([(round(m.beat, 3), m.payload) for m in messages],
                         [(0.75, bytes([0xB0, 65, 127])), (1.75, bytes([0xB0, 65, 0]))])

    def test_a_hammer_on_is_left_to_the_plugin(self):
        # MODO BASS 2 works out a hammer-on from the notes themselves; sending a
        # control for it would be inventing a mapping nobody documented
        profile = controls.load("modo-bass-2")
        self.assertEqual(profile.messages(techniques.annotate(hammer_pair(), BPM)), [])

    def test_a_profile_can_send_a_keyswitch_note_instead_of_a_cc(self):
        profile = controls.Profile("keyswitches", {"slide": [
            {"type": "note", "pitch": 24, "length": 0.1}]})
        messages = profile.messages(techniques.annotate(slide_pair(), BPM))
        self.assertEqual([(round(m.beat, 3), m.payload) for m in messages],
                         [(0.75, bytes([0x90, 24, 100])), (0.85, bytes([0x80, 24, 64]))])


class Loading(unittest.TestCase):
    def test_a_profile_loads_by_shipped_name(self):
        self.assertEqual(controls.load("modo-bass-2").name, "modo-bass-2")

    def test_a_profile_loads_from_a_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "mine.json")
            with open(path, "w") as handle:
                json.dump({"name": "mine", "map": {"accent": [
                    {"type": "cc", "cc": 11, "value": 100}]}}, handle)
            profile = controls.load(path)
        self.assertEqual(profile.name, "mine")
        self.assertEqual(profile.map["accent"][0]["cc"], 11)

    def test_a_directory_that_ends_in_json_is_a_sentence_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "mine.json")
            os.mkdir(path)
            with self.assertRaises(OSError) as caught:
                controls.load(path)
        self.assertIn("no control profile at", str(caught.exception))
        self.assertIn("mine.json", str(caught.exception))

    def test_a_cc_outside_seven_bits_is_refused_with_a_sentence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bad.json")
            with open(path, "w") as handle:
                json.dump({"name": "bad", "map": {"slide": [
                    {"type": "cc", "cc": 200, "value": 1}]}}, handle)
            with self.assertRaises(ValueError) as caught:
                controls.load(path)
        self.assertIn("200", str(caught.exception))
        self.assertIn("slide", str(caught.exception))


class Writer(unittest.TestCase):
    def test_a_control_is_written_before_the_note_it_belongs_to(self):
        track = smf.Track(name="Bass", channel=0)
        track.notes.append(smf.RawNote(45, 0.0, 1.0, 100))
        track.controls.append((0.0, bytes([0xB0, 65, 127])))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "one.mid")
            smf.write(path, smf.MidiFile(tracks=[track]))
            with open(path, "rb") as handle:
                data = handle.read()
        self.assertLess(data.index(bytes([0xB0, 65, 127])),
                        data.index(bytes([0x90, 45, 100])))

    def test_the_bass_track_gets_the_slides_its_hand_plays(self):
        part = Part("bass", "bass", notes=slide_pair(), channel=1, program=33)
        # the bass is on channel 1, so the controller goes to channel 1 too:
        # a CC on channel 0 would land on whatever instrument is listening there
        track = cli.to_track(part, "Bass", controls.load("modo-bass-2"))
        self.assertEqual([payload for _, payload in track.controls],
                         [bytes([0xB1, 65, 127]), bytes([0xB1, 65, 0])])

    def test_a_plain_track_gets_no_controls_at_all(self):
        part = Part("bass", "bass", notes=slide_pair(), channel=1, program=33)
        track = cli.to_track(part, "Bass", controls.load("none"))
        self.assertEqual(track.controls, [])


if __name__ == "__main__":
    unittest.main()
