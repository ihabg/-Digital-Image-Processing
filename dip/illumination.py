"""Correct uneven lighting by dividing a page by its estimated background.

A photographed page is roughly  image = ink and paper x lighting, so dividing by
the lighting leaves the ink and paper. Unlike gamma or stretching, the correction
differs from place to place.
"""

import cv2
import numpy as np

from dip.frequency import frequency_filter


def estimate_background(image, window=25, cutoff=0.01):
    """Estimate how bright blank paper would be at every pixel.

    1. A morphological closing (the maximum in each window, then the minimum)
       replaces ink strokes thinner than `window` with the paper around them.
    2. A strong Gaussian low-pass keeps only the slow changes: the lighting.

    Without step 1, text would pull the estimate down and come out too pale.
    """
    if image.ndim != 2 or image.dtype != np.uint8 or image.size == 0:
        raise ValueError("image must be a non-empty 2-D uint8 array")
    if window < 1 or window % 2 == 0:
        raise ValueError("window must be a positive odd number")
    paper = cv2.morphologyEx(image, cv2.MORPH_CLOSE, np.ones((window, window), np.uint8))
    return frequency_filter(paper, cutoff, "gaussian", "low")


def correct_illumination(image, window=25, cutoff=0.01):
    """Return the image with even lighting and paper close to white (255)."""
    background = np.maximum(estimate_background(image, window, cutoff), 1)
    # Use floats: 255 * image would overflow in uint8.
    result = 255.0 * image / background
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)
