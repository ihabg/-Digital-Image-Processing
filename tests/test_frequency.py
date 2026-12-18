import unittest

import cv2
import numpy as np

from dip.frequency import (
    SHAPES,
    frequency_filter,
    high_pass,
    low_pass,
    magnitude_spectrum,
    transfer_function,
)


class FrequencyTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.image = rng.integers(0, 256, (90, 121), dtype=np.uint8)

    def test_spectrum_has_zero_frequency_at_the_centre(self):
        spectrum = magnitude_spectrum(self.image)
        self.assertEqual(np.unravel_index(spectrum.argmax(), spectrum.shape), (45, 60))
        self.assertAlmostEqual(spectrum.max(), np.log1p(self.image.sum()))

    def test_flat_image_passes_low_and_is_removed_by_high(self):
        flat = np.full((40, 41), 90, dtype=np.uint8)
        for shape in SHAPES:
            with self.subTest(shape=shape):
                np.testing.assert_array_equal(low_pass(flat, 0.1, shape), flat)
                np.testing.assert_array_equal(high_pass(flat, 0.1, shape), 128)

    def test_low_and_high_add_up_to_the_image(self):
        for shape in SHAPES:
            low = frequency_filter(self.image, 0.1, shape, "low")
            high = frequency_filter(self.image, 0.1, shape, "high")
            np.testing.assert_allclose(low + high, self.image, atol=1e-8)

    def test_waves_below_the_cutoff_stay_and_above_it_go(self):
        x = np.arange(256)
        slow = np.tile(50 * np.cos(2 * np.pi * x / 32), (256, 1))  # 1/32 = 0.031
        fast = np.tile(50 * np.cos(2 * np.pi * x / 4), (256, 1))  # 1/4 = 0.25
        inner = np.s_[64:-64, 64:-64]
        result = frequency_filter(100 + slow + fast, 0.1, "ideal")
        np.testing.assert_allclose(result[inner], (100 + slow)[inner], atol=2)

    def test_values_at_the_cutoff(self):
        # 100 points wide, so 0.1 cycles per pixel is 10 points from the centre.
        point = (50, 60)
        size = (100, 100)
        self.assertAlmostEqual(
            transfer_function(size, 0.1, "gaussian")[point], np.exp(-0.5))
        self.assertAlmostEqual(
            transfer_function(size, 0.1, "butterworth")[point], 0.5)

    def test_gaussian_matches_opencv_spatial_filter(self):
        cutoff = 0.08
        sigma = 1 / (2 * np.pi * cutoff)
        spatial = cv2.GaussianBlur(
            self.image.astype(float), (31, 31), sigma, borderType=cv2.BORDER_REFLECT_101
        )
        np.testing.assert_allclose(
            frequency_filter(self.image, cutoff, "gaussian"), spatial, atol=0.05)

    def test_only_the_ideal_filter_rings_clearly(self):
        step = np.zeros((100, 200))
        step[:, 100:] = 200
        overshoot = {s: frequency_filter(step, 0.1, s).max() - 200 for s in SHAPES}
        self.assertGreater(overshoot["ideal"], 10)
        self.assertLess(overshoot["gaussian"], 0.01)
        self.assertLess(overshoot["butterworth"], overshoot["ideal"])

    def test_tiny_image_and_bad_arguments(self):
        self.assertEqual(low_pass(np.array([[7]], dtype=np.uint8), 0.1).item(), 7)
        for bad in (0, 0.6):
            with self.assertRaises(ValueError):
                low_pass(self.image, bad)
        with self.assertRaises(ValueError):
            low_pass(self.image, 0.1, "box")


if __name__ == "__main__":
    unittest.main()
