import unittest

import numpy as np

from dip.degrade import uneven_illumination
from dip.illumination import correct_illumination, estimate_background


class IlluminationTests(unittest.TestCase):
    def setUp(self):
        # About the size of our pages: on a much smaller one the same shadow is
        # steeper and the darkest corner is corrected less well.
        self.page = np.full((800, 640), 255, dtype=np.uint8)
        self.page[100:700:20, 60:580] = 0  # thin lines of "text"

    def test_even_grey_paper_becomes_white(self):
        grey = np.full((60, 80), 150, dtype=np.uint8)
        np.testing.assert_array_equal(correct_illumination(grey), 255)

    def test_shadow_is_removed_and_ink_stays_dark(self):
        shaded = uneven_illumination(self.page, 0.7)
        result = correct_illumination(shaded)
        self.assertLess(shaded[-20:, -20:].max(), 100)
        self.assertGreater(result[self.page == 255].min(), 240)
        self.assertEqual(result[self.page == 0].max(), 0)

    def test_background_ignores_thin_ink(self):
        np.testing.assert_allclose(estimate_background(self.page), 255, atol=0.5)
        self.assertLess(estimate_background(self.page, window=1).min(), 250)

    def test_black_image_and_bad_arguments(self):
        black = np.zeros((30, 30), dtype=np.uint8)
        np.testing.assert_array_equal(correct_illumination(black), 0)
        with self.assertRaises(ValueError):
            correct_illumination(self.page, window=4)
        with self.assertRaises(ValueError):
            correct_illumination(self.page.astype(float))


if __name__ == "__main__":
    unittest.main()
