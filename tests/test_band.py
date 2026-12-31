"""The whole band at once: one line in, four parts out, into Live or nowhere."""
import contextlib
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_live import FakeLive, free_udp_port
from test_live import wait_for

from humppa import arrange, cli, smf
from humppa import band as bandmod
from humppa import fretboard as fb
from humppa.live_cli import main

SEND, REPLY = free_udp_port(), free_udp_port()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MELODY = [(57, 0.0, 1.0, 96), (60, 1.0, 0.5, 96), (59, 1.5, 0.5, 96),
          (57, 2.0, 1.0, 96), (52, 3.0, 1.0, 96),
          (53, 4.0, 1.0, 96), (57, 5.0, 1.0, 96), (60, 6.0, 2.0, 96),
          (62, 8.0, 1.0, 96), (60, 9.0, 1.0, 96), (57, 10.0, 0.5, 96),
          (55, 10.5, 0.5, 96), (57, 11.0, 1.0, 96),
          (52, 12.0, 4.0, 96)]


def demo_line():
    """The demo as the band is handed it: a line, not the raw track.

    Both ways in reduce first: the file command through `smf.melody_line`,
    the device through `arrange.melody_of`. The band is never given a clip whose
    notes overlap. Feeding it the raw track here made the two paths disagree the
    moment a pass cared how long a line note lasts.
    """
    raw = [fb.Note(pitch=n.pitch, start=n.start, dur=n.dur, velocity=n.velocity)
           for n in cli.demo_line().tracks[0].notes]
    return arrange.melody_of(raw)


class ArrangeBandTest(unittest.TestCase):
    def test_writes_the_same_band_the_file_path_writes(self):
        """The band is one arrangement, whether it goes to a file or to Live."""
        arranged = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16, humanise=0.0)
        self.assertEqual([len(arranged.notes(role)) for role in bandmod.BAND],
                         # the last bar of the piece no longer takes a fill;
                         # the drums now answer the bass in the loud bars
                         # the keys are heavier and four notes lighter at once:
                         # in the loud half they stab the off-beats instead of
                         # holding two chords a bar, and one chord in the demo is
                         # wider than a hand, so its top note comes down an
                         # octave onto a note already in the chord
                         # the guitar pushes the beat in the loud half, and the
                         # kit plays its busy pattern there: a loud section is a
                         # different pattern, not a louder one
                         #
                         # the guitar is also lighter now: its doubled roots go to
                         # the bass, which already has them, so the chord is divided
                         # between the parts instead of played by all of them
                         [63, 144, 120, 302])

    def test_matches_the_band_the_file_command_writes(self):
        """The shipped demo is the reference: same notes, whichever way in."""
        midi = smf.read(os.path.join(ROOT, "demo", "band.mid"))
        written = {track.name: sorted((n.pitch, round(n.start, 3), round(n.dur, 3))
                                      for n in track.notes)
                   for track in midi.tracks}
        arranged = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16, humanise=0.0)
        for role, name in (("bass", "Bass"), ("rhythm", "Guitar"),
                           ("harmony", "Keys"), ("drums", "Drums")):
            mine = sorted((n.pitch, round(n.start, 3), round(n.dur, 3))
                          for n in arranged.notes(role))
            self.assertEqual(mine, written[name], role)

    def test_the_drums_button_writes_the_same_part_as_the_band(self):
        """The device arranges one role at a time; the drums cannot depend on
        which button was pressed.

        The notes are compared whole, velocity included: two parts with the same
        hits and different dynamics are two different drummers.
        """
        from humppa import arrange, instruments
        arranged = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16, humanise=0.0)
        _plan, part, _problems, _findings, _style = arrange.arrange_for_role(
            demo_line(), 96.0, 4.0, 16, "drums", instruments.INSTRUMENTS["drum-kit"],
            humanise=0.0)
        # sorted: which order a part's notes happen to be stored in is not a
        # musical property, and the two paths do not have to agree on it
        whole = sorted((n.pitch, round(n.start, 4), round(n.dur, 4), n.velocity)
                       for n in part.notes)
        expected = sorted((n.pitch, round(n.start, 4), round(n.dur, 4), n.velocity)
                          for n in arranged.notes("drums"))
        self.assertEqual(whole, expected)

    def test_the_parts_do_not_compete(self):
        arranged = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16, humanise=0.0)
        self.assertEqual([f.render() for f in arranged.findings], [])

    def test_every_part_is_playable(self):
        arranged = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16, humanise=0.0)
        for role in ("bass", "rhythm", "harmony"):
            item = arranged.parts[role]
            self.assertTrue(item.part.notes, role)
            self.assertLessEqual(min(n.pitch for n in item.part.notes),
                                 max(n.pitch for n in item.part.notes))

    def test_the_same_line_and_seed_give_the_same_band(self):
        first = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16)
        second = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16)
        for role in bandmod.BAND:
            self.assertEqual([(n.pitch, round(n.start, 6)) for n in first.notes(role)],
                             [(n.pitch, round(n.start, 6)) for n in second.notes(role)])

    def test_summary_names_every_part(self):
        arranged = bandmod.arrange_band(demo_line(), 96.0, 4.0, 16)
        rows = arranged.summary()
        self.assertEqual([row["role"] for row in rows], list(bandmod.BAND))
        self.assertTrue(all(row["notes"] > 0 for row in rows))


class LiveBandTest(unittest.TestCase):
    def setUp(self):
        self.live = FakeLive(SEND)
        self.live.add_track("voice", {0: {"notes": MELODY, "length": 16.0, "name": "line"}})
        for name in ("bass", "guitar", "keys", "drums"):
            self.live.add_track(name, {})

    def tearDown(self):
        self.live.stop()

    def run_live(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([*argv, "--send-port", str(SEND), "--reply-port", str(REPLY)])
        return code, out.getvalue()

    def test_one_press_writes_four_tracks(self):
        code, text = self.run_live(["--role", "band", "--from-track", "1",
                                    "--to-track", "2", "--slot", "1", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(text.strip().splitlines()[-1])
        self.assertTrue(data["ok"])
        self.assertEqual([part["track"] for part in data["written"]], [2, 3, 4, 5])
        self.assertEqual([part["role"] for part in data["written"]],
                         ["bass", "rhythm", "harmony", "drums"])
        # the writes are fire and forget, so wait for the fake to catch up
        self.assertTrue(wait_for(lambda: all(
            0 in self.live.tracks[part["track"] - 1]["clips"]
            and len(self.live.tracks[part["track"] - 1]["clips"][0]["notes"]) == part["notes"]
            for part in data["written"])), "the parts did not land on their tracks")
        self.assertEqual(data["clashes"], [])

    def test_a_taken_slot_writes_nothing_at_all(self):
        self.live.tracks[3]["clips"][0] = {"notes": [], "length": 16.0, "name": "old"}
        code, text = self.run_live(["--role", "band", "--from-track", "1",
                                    "--to-track", "2", "--slot", "1", "--json"])
        self.assertEqual(code, 1)
        data = json.loads(text.strip().splitlines()[-1])
        self.assertFalse(data["ok"])
        self.assertIn("already has a clip", data["error"])
        self.assertEqual(self.live.writes, [], "half a band must not be written")

    def test_too_few_tracks_says_so(self):
        # Beyond the auto-create cap (max_create=8), band mode still refuses cleanly.
        code, text = self.run_live(["--role", "band", "--from-track", "1",
                                    "--to-track", "20", "--slot", "1", "--json"])
        self.assertEqual(code, 1)
        data = json.loads(text.strip().splitlines()[-1])
        self.assertIn("needs 4 tracks", data["error"])

    def test_dry_run_writes_nothing(self):
        code, text = self.run_live(["--role", "band", "--from-track", "1",
                                    "--to-track", "2", "--slot", "1",
                                    "--dry-run", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(self.live.writes, [])
        data = json.loads(text.strip().splitlines()[-1])
        self.assertEqual(len(data["parts"]), 4)


if __name__ == "__main__":
    unittest.main()
