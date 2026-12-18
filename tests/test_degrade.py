import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dip import degrade
from dip.io_utils import read_gray, write_image
from make_degraded import main


class DegradeTests(unittest.TestCase):
    def setUp(self):
        self.image = np.full((200, 300), 128, dtype=np.uint8)

    def test_gaussian_noise_has_requested_spread(self):
        noisy = degrade.gaussian_noise(self.image, 20, np.random.default_rng(0))
        self.assertAlmostEqual(noisy.mean(), 128, delta=1)
        self.assertAlmostEqual(noisy.std(), 20, delta=1)

    def test_salt_pepper_changes_requested_share(self):
        noisy = degrade.salt_pepper_noise(self.image, 0.1, np.random.default_rng(0))
        self.assertAlmostEqual((noisy == 0).mean(), 0.05, delta=0.01)
        self.assertAlmostEqual((noisy == 255).mean(), 0.05, delta=0.01)
        self.assertEqual(set(np.unique(noisy)), {0, 128, 255})

    def test_uneven_illumination_darkens_one_corner(self):
        shaded = degrade.uneven_illumination(self.image, 0.5)
        self.assertEqual(shaded[0, 0], 128)
        self.assertEqual(shaded[-1, -1], 64)

    def test_blur_softens_an_edge(self):
        self.image[:, 150:] = 255
        blurred = degrade.blur(self.image, 1.5)
        self.assertEqual(blurred.shape, self.image.shape)
        self.assertTrue(128 < blurred[100, 150] < 255)

    def test_low_contrast_squeezes_the_range(self):
        ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)
        faded = degrade.low_contrast(ramp, 100, 170)
        self.assertEqual((faded.min(), faded.max()), (100, 170))


class ScriptTests(unittest.TestCase):
    def test_same_seed_gives_same_files_even_with_more_images(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            image = np.full((40, 40), 200, dtype=np.uint8)
            write_image(root / "clean" / "page2.png", image)
            main(["--input", str(root / "clean"), "--output", str(root / "one")])
            write_image(root / "clean" / "page1.png", image)
            main(["--input", str(root / "clean"), "--output", str(root / "two")])

            with open(root / "two" / "pairs.csv", encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 10)
            for path in (root / "one").glob("*.png"):
                np.testing.assert_array_equal(
                    read_gray(path), read_gray(root / "two" / path.name)
                )


if __name__ == "__main__":
    unittest.main()
