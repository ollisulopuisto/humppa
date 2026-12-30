"""The piano roll is a picture, so its text has to be readable.

Small grey text on a near-black plot is the easiest thing to get wrong in a
figure nobody looks at twice. Every text colour the renderer uses is checked
against the background it is drawn on at the WCAG AA ratio for small text.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from humppa import render


def _have_matplotlib():
    try:
        import matplotlib  # noqa: F401
        return True
    except ImportError:
        return False


class TabTest(unittest.TestCase):
    def tab(self, bars=8):
        from humppa import cli, render, fretboard as fb
        plan, bundle, parts, _ = cli.arrange(cli.demo_line(), _args())
        return render.ascii_tab(parts["bass"].notes, bars, plan.bar_len, fb.BASS)

    def test_every_system_is_ruled_with_its_bar_numbers(self):
        """A tab with no bar numbers does not say which bar you are in."""
        text = self.tab(8)
        systems = text.split("\n\n")
        self.assertEqual(len(systems), 2, systems)
        for index, system in enumerate(systems):
            lines = system.split("\n")
            ruler, strings = lines[0], lines[1:]
            first_bar = index * 4 + 1
            for bar in range(first_bar, first_bar + 4):
                self.assertIn(str(bar), ruler)
            self.assertEqual(ruler.count("|"), 5, ruler)
            for line in strings:
                self.assertEqual(line.count("|"), 5, line)

    def test_the_ruler_lines_up_with_the_strings(self):
        text = self.tab(4)
        lines = text.split("\n")
        ruler = lines[0]
        bar_marks = [i for i, ch in enumerate(ruler) if ch == "|"]
        for line in lines[1:]:
            self.assertEqual([i for i, ch in enumerate(line) if ch == "|"], bar_marks)


class ContrastTest(unittest.TestCase):
    def test_every_text_colour_is_readable_on_its_background(self):
        for name, (ink, paper) in render.INK.items():
            ratio = render.contrast_ratio(ink, paper)
            self.assertGreaterEqual(
                ratio, 4.5, f"{name}: {ink} on {paper} is {ratio:.1f}:1, "
                            f"below the 4.5:1 AA ratio for small text")

    def test_the_contrast_helper_agrees_with_known_values(self):
        self.assertAlmostEqual(render.contrast_ratio("#ffffff", "#000000"), 21.0, 1)
        self.assertAlmostEqual(render.contrast_ratio("#ffffff", "#ffffff"), 1.0, 2)
        self.assertAlmostEqual(render.contrast_ratio("#767676", "#ffffff"), 4.54, 1)

    @unittest.skipUnless(_have_matplotlib(), "matplotlib is not installed")
    def test_no_chord_name_is_drawn_on_top_of_a_note(self):
        """A chord label that sits on the notes is a label nobody can read."""
        import tempfile
        from humppa import cli, render
        plan, bundle, _, _ = cli.arrange(cli.demo_line(), _args())
        path = os.path.join(tempfile.mkdtemp(), "roll.png")
        figure = render.piano_roll(plan, bundle, path)
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        overlaps = []
        for axes in figure.axes:
            labels = [t for t in axes.texts if t.get_gid() == "chord"]
            notes = [p for p in axes.patches if p.get_gid() == "note"]
            for label in labels:
                box = label.get_window_extent(renderer)
                for note in notes:
                    if box.overlaps(note.get_window_extent(renderer)):
                        overlaps.append((label.get_text(), label.get_position()))
                        break
        self.assertEqual(overlaps, [], f"{len(overlaps)} chord names sit on notes")

    @unittest.skipUnless(_have_matplotlib(), "matplotlib is not installed")
    def test_no_section_name_is_drawn_on_top_of_a_note(self):
        """The section letters used to sit on the kick row at the lane's edge."""
        import tempfile
        from humppa import cli, render
        plan, bundle, _, _ = cli.arrange(cli.demo_line(), _args())
        path = os.path.join(tempfile.mkdtemp(), "roll.png")
        figure = render.piano_roll(plan, bundle, path)
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        sections = []
        for axes in figure.axes:
            for text in axes.texts:
                if text.get_gid() == "section":
                    sections.append((text.get_text(), text.get_window_extent(renderer)))
        self.assertEqual(len(sections), len(plan.sections),
                         "every section needs its name in the strip")
        for axes in figure.axes:
            for patch in axes.patches:
                if patch.get_gid() != "note":
                    continue
                box = patch.get_window_extent(renderer)
                for name, section_box in sections:
                    self.assertFalse(box.overlaps(section_box),
                                     f"section {name} is drawn on a note")

    @unittest.skipUnless(_have_matplotlib(), "matplotlib is not installed")
    def test_no_label_is_cut_off_by_the_edge(self):
        """A lane label half outside the figure is a label nobody can read."""
        import tempfile
        from humppa import cli, render
        plan, bundle, _, _ = cli.arrange(cli.demo_line(), _args())
        path = os.path.join(tempfile.mkdtemp(), "roll.png")
        figure = render.piano_roll(plan, bundle, path)
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        width, height = figure.canvas.get_width_height()
        cut = []
        for axes in figure.axes:
            label = axes.yaxis.label
            box = label.get_window_extent(renderer)
            if box.x0 < 0 or box.x1 > width or box.y0 < 0 or box.y1 > height:
                cut.append((label.get_text(), round(box.x0)))
        self.assertEqual(cut, [], f"{len(cut)} lane labels run off the figure")

    @unittest.skipUnless(_have_matplotlib(), "matplotlib is not installed")
    def test_the_drum_lane_names_its_rows(self):
        """A drum lane with unlabelled heights does not say which drum was hit."""
        import tempfile
        from humppa import cli, render
        plan, bundle, _, _ = cli.arrange(cli.demo_line(), _args())
        path = os.path.join(tempfile.mkdtemp(), "roll.png")
        figure = render.piano_roll(plan, bundle, path)
        figure.canvas.draw()
        drums = figure.axes[-1]
        labels = [t.get_text() for t in drums.get_yticklabels()]
        self.assertEqual(labels, [name for name, _ in render.DRUM_ROWS], labels)
        for note in bundle["drums"]:
            self.assertIn(note.pitch, render.DRUM_ROW_OF,
                          f"pitch {note.pitch} has no row of its own")
        rows = list(drums.get_yticks())
        self.assertEqual(len(set(rows)), len(rows), "two drums share a row height")
        self.assertGreaterEqual(min(b - a for a, b in zip(rows, rows[1:])), 1.0,
                                "the drum labels are drawn closer than a line height")
        # a hit has to land on the row its name is beside
        for patch in drums.patches:
            if patch.get_gid() != "note":
                continue
            middle = patch.get_y() + patch.get_height() / 2
            self.assertIn(round(middle), rows, "a hit is drawn between two rows")

    @unittest.skipUnless(_have_matplotlib(), "matplotlib is not installed")
    def test_the_picture_still_draws(self):
        import tempfile
        from humppa import cli, smf
        midi = cli.demo_line()
        path = os.path.join(tempfile.mkdtemp(), "roll.png")
        plan, bundle, _, _ = cli.arrange(midi, _args())
        render.piano_roll(plan, bundle, path)
        self.assertTrue(os.path.getsize(path) > 10000)


def _args():
    import argparse
    return argparse.Namespace(tempo=96.0, key=None, llm="off", seed=7,
                              endpoint=None, model=None, temperature=0.0,
                              timeout=1.0, max_calls=0)


if __name__ == "__main__":
    unittest.main()


class PlanSheetCellTest(unittest.TestCase):
    """The plan sheet is a document: one line per note, whatever came in."""

    def sheet(self, text):
        import tempfile
        from humppa import cli, render
        plan, _, _, _ = cli.arrange(cli.demo_line(), _args())
        plan.log(text)
        path = os.path.join(tempfile.mkdtemp(), "plan.md")
        render.plan_sheet(plan, path, {"bass": []}, [], "rules only", "your line")
        with open(path) as handle:
            return handle.read()

    def test_a_reason_with_a_newline_does_not_break_the_list(self):
        """A model's answer is text from outside: it may not restructure the file."""
        from humppa import cli
        plan, _, _, _ = cli.arrange(cli.demo_line(), _args())
        before = len(plan.decisions)
        text = self.sheet("bar 1: model chose Am\nand the next line runs on")
        bullets = [line for line in text.split("\n") if line.startswith("- ")]
        section = text.split("## Decisions")[-1]
        bullets = [line for line in section.split("\n") if line.startswith("- ")]
        self.assertEqual(len(bullets), before + 1, bullets[-3:])
        self.assertTrue(any("model chose Am and the next line" in b for b in bullets),
                        bullets[-2:])

    def test_a_very_long_reason_is_cut_short(self):
        text = self.sheet("bar 1: model chose Am because " + "and " * 400)
        lines = [line for line in text.split("\n") if "model chose Am" in line]
        self.assertEqual(len(lines), 1)
        self.assertLess(len(lines[0]), 400, len(lines[0]))
