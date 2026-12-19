import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dip.io_utils import read_gray, write_image
from dip.pipeline import run_pipeline
from gui import FINAL_PIPELINE, STEPS, build_functions, default_settings, match_size
from main import METHODS, main

# These tests check the processing behind the window, so they need no screen.


class GuiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.image = np.random.default_rng(0).integers(40, 220, (60, 70), dtype=np.uint8)
        write_image(self.folder / "page.png", self.image)

    def command_line(self, *options):
        with contextlib.redirect_stdout(io.StringIO()):
            main([str(self.folder / "page.png"), "--output", str(self.folder), *options])
        return read_gray(sorted((self.folder / "page").glob("*.png"))[-1])

    def window(self, *chosen):
        return run_pipeline(self.image, build_functions(chosen))[-1][1]

    def test_every_method_is_offered(self):
        self.assertEqual(set(STEPS), set(METHODS))

    def test_defaults_match_the_command_line(self):
        for method in STEPS:
            with self.subTest(method=method):
                for old in (self.folder / "page").glob("*.png"):
                    old.unlink()
                np.testing.assert_array_equal(
                    self.window((method, default_settings(method))),
                    self.command_line("--steps", method),
                )

    def test_final_pipeline_matches_the_command_line(self):
        np.testing.assert_array_equal(
            self.window(*[(m, default_settings(m)) for m in FINAL_PIPELINE]),
            self.command_line("--steps", "stretch", "median", "flatten"),
        )

    def test_each_step_keeps_its_own_settings(self):
        result = self.window(("median", {"ksize": 3}), ("median", {"ksize": 7}))
        once = self.window(("median", {"ksize": 3}))
        expected = run_pipeline(once, build_functions([("median", {"ksize": 7})]))[-1][1]
        np.testing.assert_array_equal(result, expected)

    def test_clean_page_is_resized_to_the_open_image(self):
        for shape in ((30, 35), (120, 100)):
            self.assertEqual(match_size(self.image, shape).shape, shape)


if __name__ == "__main__":
    unittest.main()
