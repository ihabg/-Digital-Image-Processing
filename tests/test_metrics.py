import math
import unittest

import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from dip.metrics import psnr, ssim


def skimage_ssim(ref, img, data_range=255):
    """skimage set to an 11x11 Gaussian window (sigma 1.5) and K1, K2 defaults."""
    return structural_similarity(
        ref,
        img,
        data_range=data_range,
        gaussian_weights=True,
        sigma=1.5,
        use_sample_covariance=False,
        K1=0.01,
        K2=0.03,
    )


class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(0)
        # A gradient with texture, away from 0 and 255 so noise is not clipped.
        ramp = np.tile(np.linspace(60, 190, 64), (48, 1))
        self.ref = np.rint(ramp + self.rng.uniform(-20, 20, ramp.shape)).astype(np.uint8)

    def add_noise(self, sigma):
        noisy = self.ref + self.rng.normal(0, sigma, self.ref.shape)
        return np.clip(np.rint(noisy), 0, 255).astype(np.uint8)

    def test_identical_images(self):
        self.assertEqual(psnr(self.ref, self.ref.copy()), math.inf)
        self.assertEqual(ssim(self.ref, self.ref.copy()), 1.0)

    def test_psnr_of_known_error(self):
        ref = np.full((12, 12), 100, dtype=np.uint8)
        # Every pixel differs by 10, so MSE = 100. img > ref would wrap in uint8.
        expected = 10 * math.log10(255**2 / 100)
        self.assertAlmostEqual(psnr(ref, ref + 10), expected, places=10)
        self.assertAlmostEqual(psnr(ref, ref - 10), expected, places=10)

    def test_psnr_of_gaussian_noise(self):
        ref = np.full((512, 512), 128.0)
        noisy = ref + self.rng.normal(0, 10, ref.shape)
        self.assertAlmostEqual(psnr(ref, noisy), 20 * math.log10(255 / 10), delta=0.1)

    def test_more_noise_lowers_both_metrics(self):
        weak, strong = self.add_noise(5), self.add_noise(30)
        self.assertGreater(psnr(self.ref, weak), psnr(self.ref, strong))
        self.assertGreater(ssim(self.ref, weak), ssim(self.ref, strong))

    def test_matches_skimage(self):
        for sigma in (2, 15, 50):
            img = self.add_noise(sigma)
            with self.subTest(sigma=sigma):
                self.assertAlmostEqual(
                    ssim(self.ref, img), skimage_ssim(self.ref, img), delta=1e-3
                )
                self.assertAlmostEqual(
                    psnr(self.ref, img),
                    peak_signal_noise_ratio(self.ref, img, data_range=255),
                    delta=1e-3,
                )

    def test_matches_skimage_on_unit_range_floats_and_smallest_image(self):
        ref = self.rng.random((11, 11))
        img = np.clip(ref + self.rng.normal(0, 0.1, ref.shape), 0, 1)
        self.assertAlmostEqual(
            ssim(ref, img, data_range=1), skimage_ssim(ref, img, data_range=1), delta=1e-3
        )

    def test_invalid_arguments_are_rejected(self):
        good = np.zeros((11, 11))
        cases = [
            (good, np.zeros((11, 12)), 255),
            (np.zeros((11, 11, 3)), np.zeros((11, 11, 3)), 255),
            (np.zeros((0, 0)), np.zeros((0, 0)), 255),
            (good, np.full((11, 11), np.nan), 255),
            (good, good + 1j, 255),
            (good, good, 0),
        ]
        for metric in (psnr, ssim):
            for index, (ref, img, data_range) in enumerate(cases):
                with self.subTest(metric=metric.__name__, case=index):
                    with self.assertRaises(ValueError):
                        metric(ref, img, data_range)
        with self.assertRaises(ValueError):
            ssim(np.zeros((10, 20)), np.zeros((10, 20)))


if __name__ == "__main__":
    unittest.main()
