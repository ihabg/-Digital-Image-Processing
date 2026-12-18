import unittest

import numpy as np

from experiments.exp3_smoothing import (
    CUTOFFS,
    float_smoother,
    gaussian_size,
    matched_sigma,
    mean_size,
    ringing,
)


class SmoothingComparisonTests(unittest.TestCase):
    def setUp(self):
        # White noise is the hardest case: it has energy at every frequency.
        rng = np.random.default_rng(0)
        self.image = rng.integers(0, 256, (90, 121)).astype(np.float64)

    def largest_difference(self, cutoff):
        """Largest gap, borders included, between the two Gaussian filters."""
        frequency = float_smoother("gaussian", cutoff)(self.image)
        spatial = float_smoother("spatial gaussian", cutoff)(self.image)
        return np.abs(frequency - spatial).max()

    def test_kernel_sizes(self):
        for cutoff in CUTOFFS:
            with self.subTest(cutoff=cutoff):
                self.assertGreaterEqual(gaussian_size(cutoff), 6 * matched_sigma(cutoff) + 1)
        self.assertEqual([gaussian_size(c) for c in CUTOFFS], [21, 11, 7, 5])
        self.assertEqual([mean_size(c) for c in CUTOFFS], [11, 5, 3, 3])

    def test_gaussians_match_at_low_cutoffs(self):
        for cutoff in (0.05, 0.1):
            with self.subTest(cutoff=cutoff):
                self.assertLess(self.largest_difference(cutoff), 0.2)

    def test_match_weakens_at_high_cutoffs(self):
        # A known limit, not a bug: sigma is below 1 pixel, and the sampled
        # kernel no longer has the frequency response of the continuous Gaussian.
        self.assertLess(self.largest_difference(0.2), 4)
        self.assertGreater(self.largest_difference(0.3), 10)

    def test_ideal_overshoots_more_than_gaussian(self):
        for cutoff in CUTOFFS:
            with self.subTest(cutoff=cutoff):
                ideal, _ = ringing(float_smoother("ideal", cutoff))
                gaussian, _ = ringing(float_smoother("gaussian", cutoff))
                self.assertGreater(ideal, gaussian + 2)

    def test_spatial_filters_never_overshoot(self):
        # Their weights are all positive, so the output stays between the inputs.
        for method in ("spatial gaussian", "spatial mean"):
            for cutoff in CUTOFFS:
                with self.subTest(method=method, cutoff=cutoff):
                    overshoot, width = ringing(float_smoother(method, cutoff))
                    self.assertAlmostEqual(overshoot, 0)
                    self.assertEqual(width, 0)


if __name__ == "__main__":
    unittest.main()
