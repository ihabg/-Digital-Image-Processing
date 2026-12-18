"""Intensity transformations and histogram equalization.

Each transformation builds a lookup table with one output value for each of the
256 input values, then applies it as table[image]. Images are 2-D uint8.
"""

import numpy as np

LEVELS = 256


def _check_image(image):
    if image.ndim != 2 or image.dtype != np.uint8 or image.size == 0:
        raise ValueError("image must be a non-empty 2-D uint8 array")


def _to_table(values):
    return np.clip(np.rint(values), 0, 255).astype(np.uint8)


def gamma_correction(image, gamma):
    """Apply s = 255 * (r / 255) ** gamma.

    gamma < 1 brightens the image, gamma > 1 darkens it. 0 and 255 never change.
    """
    _check_image(image)
    if not gamma > 0:
        raise ValueError("gamma must be greater than 0")
    levels = np.arange(LEVELS)
    return _to_table(255 * (levels / 255) ** gamma)[image]


def contrast_stretch(image, low_percent=1, high_percent=99):
    """Map the chosen percentiles to 0 and 255, and everything between linearly.

    Percentiles instead of the minimum and maximum stop a few extreme pixels
    from deciding the result. Use 0 and 100 for a plain min-max stretch.
    """
    _check_image(image)
    if not 0 <= low_percent < high_percent <= 100:
        raise ValueError("percentiles must satisfy 0 <= low < high <= 100")
    low, high = np.percentile(image, [low_percent, high_percent])
    if high == low:  # nothing to stretch
        return image.copy()
    levels = np.arange(LEVELS)
    return _to_table(255 * (levels - low) / (high - low))[image]


def histogram(image):
    """Return how many pixels have each value from 0 to 255."""
    _check_image(image)
    return np.bincount(image.ravel(), minlength=LEVELS)


def equalize_histogram(image):
    """Equalize the histogram from scratch, using only NumPy.

    s = 255 * (cdf(r) - cdf_min) / (pixels - cdf_min)

    cdf(r) is the number of pixels with value r or less, and cdf_min is the cdf
    of the darkest value present, so that value maps to 0 and the brightest to
    255. cv2.equalizeHist uses the same mapping.
    """
    _check_image(image)
    cdf = np.cumsum(histogram(image))
    cdf_min = cdf[cdf > 0][0]
    if cdf_min == image.size:  # a single grey level: nothing to spread
        return image.copy()
    return _to_table(255 * (cdf - cdf_min) / (image.size - cdf_min))[image]
