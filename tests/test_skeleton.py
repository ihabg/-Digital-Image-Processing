import tempfile
import unittest
from pathlib import Path

import numpy as np

from dip.frequency import low_pass
from dip.intensity import equalize_histogram, gamma_correction
from dip.io_utils import read_gray, write_image
from dip.pipeline import run_pipeline
from main import main


class SkeletonTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.image = np.arange(256, dtype=np.uint8).reshape(16, 16)

    def test_png_round_trip_with_arabic_filename(self):
        path = self.folder / "صورة.png"
        write_image(path, self.image)
        np.testing.assert_array_equal(read_gray(path), self.image)

    def test_unreadable_image_is_rejected(self):
        path = self.folder / "bad.png"
        path.write_text("not an image")
        with self.assertRaises(ValueError):
            read_gray(path)

    def test_pipeline_runs_in_order_and_keeps_intermediates(self):
        steps = [("half", lambda x: x // 2), ("plus_one", lambda x: x + 1)]
        results = run_pipeline(self.image, steps)
        self.assertEqual([name for name, _ in results], ["input", "half", "plus_one"])
        np.testing.assert_array_equal(results[-1][1], self.image // 2 + 1)

    def test_command_line_saves_output(self):
        source = self.folder / "photo.png"
        write_image(source, self.image)
        main([str(source), "--output", str(self.folder / "out")])
        self.assertTrue((self.folder / "out" / "photo" / "00_input.png").is_file())

    def test_command_line_applies_steps_in_order(self):
        source = self.folder / "photo.png"
        write_image(source, self.image)
        main([str(source), "--output", str(self.folder / "out"),
              "--steps", "equalize", "gamma", "--gamma", "2"])
        saved = sorted(p.name for p in (self.folder / "out" / "photo").iterdir())
        self.assertEqual(saved, ["00_input.png", "01_equalize.png", "02_gamma.png"])
        result = read_gray(self.folder / "out" / "photo" / "02_gamma.png")
        expected = gamma_correction(equalize_histogram(self.image), 2)
        np.testing.assert_array_equal(result, expected)

    def test_command_line_passes_frequency_options(self):
        source = self.folder / "photo.png"
        write_image(source, self.image)
        main([str(source), "--output", str(self.folder / "out"),
              "--steps", "lowpass", "highpass", "--cutoff", "0.1", "--shape", "ideal"])
        result = read_gray(self.folder / "out" / "photo" / "01_lowpass.png")
        np.testing.assert_array_equal(result, low_pass(self.image, 0.1, "ideal"))


if __name__ == "__main__":
    unittest.main()
