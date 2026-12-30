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
