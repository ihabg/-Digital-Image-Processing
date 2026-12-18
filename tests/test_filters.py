import unittest

import cv2
import numpy as np

from dip.filters import (
    convolve2d,
    gaussian_filter,
    gaussian_kernel,
    mean_filter,
    mean_kernel,
    median_filter,
)
from dip.pipeline import run_pipeline

BORDERS = {
    "reflect": cv2.BORDER_REFLECT_101,
    "replicate": cv2.BORDER_REPLICATE,
    "constant": cv2.BORDER_CONSTANT,
}


def opencv_convolve(image, kernel, border):
    """filter2D computes correlation, so flip both axes to get convolution."""
    return cv2.filter2D(
        image.astype(np.float64), cv2.CV_64F, cv2.flip(kernel, -1), borderType=border
    )


class HandCheckedTests(unittest.TestCase):
    # Output(y, x) = pixel below (y+1, x) + 2 * pixel up-left (y-1, x-1).
    image = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype=np.float64)
    kernel = np.array([[0, 1, 0], [0, 0, 0], [0, 0, 2]], dtype=np.float64)

    def test_each_border_mode(self):
        expected = {
            "constant": [[4, 5, 6], [7, 10, 13], [0, 8, 10]],
            "replicate": [[6, 7, 10], [9, 10, 13], [15, 16, 19]],
            "reflect": [[14, 13, 16], [11, 10, 13], [14, 13, 16]],
        }
        for border, values in expected.items():
            with self.subTest(border=border):
                result = convolve2d(self.image, self.kernel, border)
                np.testing.assert_array_equal(result, values)

    def test_kernel_is_flipped(self):
        unflipped = cv2.filter2D(
            self.image, cv2.CV_64F, self.kernel, borderType=cv2.BORDER_CONSTANT
        )
        result = convolve2d(self.image, self.kernel, "constant")
        self.assertFalse(np.array_equal(result, unflipped))

    def test_nonzero_constant_fill(self):
        result = convolve2d(np.zeros((1, 1)), np.ones((3, 3)), "constant", fill=2)
        self.assertEqual(result[0, 0], 16)


class OpenCVComparisonTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.image = rng.integers(0, 256, (23, 31), dtype=np.uint8)
        self.kernels = [rng.normal(size=shape) for shape in [(3, 3), (5, 7), (7, 1)]]

    def test_convolution_matches_filter2d(self):
        for border, cv_border in BORDERS.items():
            for kernel in self.kernels:
                with self.subTest(border=border, shape=kernel.shape):
                    np.testing.assert_allclose(
                        convolve2d(self.image, kernel, border),
                        opencv_convolve(self.image, kernel, cv_border),
                        atol=1e-8,
                    )

    def test_kernel_larger_than_image(self):
        image = self.image[:3, :4]
        kernel = self.kernels[1]
        for border, cv_border in BORDERS.items():
            with self.subTest(border=border):
                np.testing.assert_allclose(
                    convolve2d(image, kernel, border),
                    opencv_convolve(image, kernel, cv_border),
                    atol=1e-8,
                )

    def test_mean_matches_opencv_blur(self):
        for border, cv_border in BORDERS.items():
            for size in (3, 5, 7):
                with self.subTest(border=border, size=size):
                    np.testing.assert_array_equal(
                        mean_filter(self.image, size, border),
                        cv2.blur(self.image, (size, size), borderType=cv_border),
                    )

    def test_gaussian_matches_opencv(self):
        image = self.image.astype(np.float64)
        for border, cv_border in BORDERS.items():
            for size, sigma in [(3, 0.8), (5, 1.2), (9, 2.0)]:
                with self.subTest(border=border, size=size):
                    np.testing.assert_allclose(
                        gaussian_filter(image, size, sigma, border),
                        cv2.GaussianBlur(
                            image, (size, size), sigma, borderType=cv_border
                        ),
                        atol=1e-8,
                    )


class FilterTests(unittest.TestCase):
    def test_kernels_are_normalised(self):
        self.assertAlmostEqual(mean_kernel(5).sum(), 1.0)
        self.assertAlmostEqual(gaussian_kernel(5).sum(), 1.0)
        expected = cv2.getGaussianKernel(5, 1.2)
        np.testing.assert_allclose(gaussian_kernel(5, 1.2), expected @ expected.T)

    def test_median_matches_manual_replicate_median(self):
        image = np.random.default_rng(1).integers(0, 256, (8, 9), dtype=np.uint8)
        for size in (3, 5):
            padded = np.pad(image, size // 2, mode="edge")
            windows = np.lib.stride_tricks.sliding_window_view(padded, (size, size))
            np.testing.assert_array_equal(
                median_filter(image, size), np.median(windows, axis=(2, 3))
            )

    def test_uint8_is_preserved_and_input_is_unchanged(self):
        image = np.full((5, 5), 255, dtype=np.uint8)
        steps = [
            ("mean", mean_filter),
            ("gaussian", gaussian_filter),
            ("median", median_filter),
        ]
        for name, result in run_pipeline(image, steps):
            with self.subTest(step=name):
                self.assertEqual(result.dtype, np.uint8)
                np.testing.assert_array_equal(result, image)

    def test_invalid_arguments_are_rejected(self):
        image = np.zeros((4, 4), dtype=np.uint8)
        calls = [
            lambda: convolve2d(image, np.ones((2, 2))),
            lambda: convolve2d(image, np.ones((3, 3)), "wrap"),
            lambda: convolve2d(np.zeros((4, 4, 3)), np.ones((3, 3))),
            lambda: mean_filter(image, 4),
            lambda: gaussian_filter(image, 3, sigma=0),
            lambda: median_filter(image, 1),
            lambda: median_filter(image.astype(np.float64), 3),
        ]
        for index, call in enumerate(calls):
            with self.subTest(call=index), self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
