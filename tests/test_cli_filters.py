import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dip.filters import gaussian_filter, mean_filter, median_filter
from dip.io_utils import read_gray, write_image
from main import main


class CommandLineFilterTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.image = np.random.default_rng(0).integers(0, 256, (12, 15), dtype=np.uint8)
        self.source = self.folder / "page.png"
        write_image(self.source, self.image)

    def run_main(self, *options):
        with contextlib.redirect_stdout(io.StringIO()):
            main([str(self.source), "--output", str(self.folder / "out"), *options])

    def saved(self, name):
        return read_gray(self.folder / "out" / "page" / name)

    def test_default_options(self):
        expected = {
            "mean": mean_filter(self.image, 3, "reflect"),
            "gaussian": gaussian_filter(self.image, 3, None, "reflect"),
            "median": median_filter(self.image, 3),
        }
        for method, result in expected.items():
            with self.subTest(method=method):
                self.run_main("--steps", method)
                np.testing.assert_array_equal(self.saved(f"01_{method}.png"), result)

    def test_options_reach_the_filters(self):
        cases = [
            ("mean", ["--ksize", "5", "--border", "constant"],
             mean_filter(self.image, 5, "constant")),
            ("gaussian", ["--ksize", "7", "--sigma", "2", "--border", "replicate"],
             gaussian_filter(self.image, 7, 2, "replicate")),
            ("median", ["--ksize", "5"], median_filter(self.image, 5)),
        ]
        for method, options, result in cases:
            with self.subTest(method=method):
                self.run_main("--steps", method, *options)
                np.testing.assert_array_equal(self.saved(f"01_{method}.png"), result)

    def test_filters_chain_in_order(self):
        self.run_main("--steps", "median", "gaussian")
        expected = gaussian_filter(median_filter(self.image, 3))
        np.testing.assert_array_equal(self.saved("02_gaussian.png"), expected)

    def test_invalid_options_are_rejected(self):
        cases = [
            ["--ksize", "4"], ["--ksize", "1"], ["--sigma", "0"],
            ["--sigma", "nan"], ["--border", "wrap"],
        ]
        for options in cases:
            with self.subTest(options=options):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit):
                        self.run_main("--steps", "gaussian", *options)


if __name__ == "__main__":
    unittest.main()
