import unittest

import cv2
import numpy as np

from dip.intensity import (
    contrast_stretch,
    equalize_histogram,
    gamma_correction,
    histogram,
)


class IntensityTests(unittest.TestCase):
    def setUp(self):
        self.ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)

    def test_gamma_direction_and_fixed_ends(self):
        np.testing.assert_array_equal(gamma_correction(self.ramp, 1), self.ramp)
        self.assertEqual(gamma_correction(self.ramp, 0.5)[4, 0], 128)  # r = 64
        self.assertEqual(gamma_correction(self.ramp, 2)[8, 0], 64)  # r = 128
        for gamma in (0.5, 2):
            result = gamma_correction(self.ramp, gamma)
            self.assertEqual((result[0, 0], result[-1, -1]), (0, 255))

    def test_stretch_uses_full_range(self):
        image = np.array([[100, 120], [135, 170]], dtype=np.uint8)
        np.testing.assert_array_equal(
            contrast_stretch(image, 0, 100), [[0, 73], [128, 255]]
        )

    def test_percentiles_ignore_rare_extremes(self):
        image = np.tile(np.arange(100, 151, dtype=np.uint8), (100, 1))
        image[0, 0], image[0, 1] = 0, 255
        result = contrast_stretch(image, 1, 99)
        self.assertEqual((result[5, 0], result[5, -1]), (0, 255))

    def test_equalization_by_hand(self):
        # Values 50, 100, 150, 200 have cdf 1, 2, 4, 8, so cdf_min = 1 and
        # s = 255 * (cdf - 1) / 7 = 0, 36, 109, 255.
        image = np.array([[50, 100, 150, 150], [200, 200, 200, 200]], dtype=np.uint8)
        np.testing.assert_array_equal(
            equalize_histogram(image), [[0, 36, 109, 109], [255, 255, 255, 255]]
        )

    def test_equalization_matches_opencv(self):
        rng = np.random.default_rng(0)
        for low, high in [(0, 256), (100, 171), (200, 256), (30, 32)]:
            for shape in [(64, 48), (7, 11)]:
                image = rng.integers(low, high, shape, dtype=np.uint8)
                with self.subTest(low=low, high=high, shape=shape):
                    difference = cv2.absdiff(
                        equalize_histogram(image), cv2.equalizeHist(image)
                    )
                    self.assertLessEqual(difference.max(), 1)

    def test_flat_image_is_unchanged(self):
        flat = np.full((5, 5), 77, dtype=np.uint8)
        np.testing.assert_array_equal(equalize_histogram(flat), flat)
        np.testing.assert_array_equal(contrast_stretch(flat), flat)

    def test_histogram_counts_every_pixel(self):
        counts = histogram(np.array([[0, 0], [5, 255]], dtype=np.uint8))
        self.assertEqual((counts[0], counts[5], counts[255], counts.sum()), (2, 1, 1, 4))

    def test_bad_arguments_are_rejected(self):
        with self.assertRaises(ValueError):
            gamma_correction(self.ramp, 0)
        with self.assertRaises(ValueError):
            contrast_stretch(self.ramp, 90, 10)
        with self.assertRaises(ValueError):
            equalize_histogram(self.ramp.astype(float))


if __name__ == "__main__":
    unittest.main()
