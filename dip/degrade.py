"""Controlled degradations for clean grayscale images.

Every function takes a 2-D uint8 image and returns a new one of the same size.
"""

import cv2
import numpy as np


def _to_uint8(values):
    return np.clip(np.rint(values), 0, 255).astype(np.uint8)


def gaussian_noise(image, sigma, rng):
    """Add normally distributed noise with standard deviation `sigma`."""
    return _to_uint8(image + rng.normal(0, sigma, image.shape))


def salt_pepper_noise(image, amount, rng):
    """Turn about `amount` (0-1) of the pixels black or white, half each."""
    chance = rng.random(image.shape)
    result = image.copy()
    result[chance < amount / 2] = 0
    result[(chance >= amount / 2) & (chance < amount)] = 255
    return result


def uneven_illumination(image, strength):
    """Darken the image gradually from the top-left to the bottom-right.

    The top-left corner is unchanged; the bottom-right keeps 1 - `strength`
    of its brightness.
    """
    rows, columns = image.shape
    down = np.linspace(0, 1, rows)[:, None]
    across = np.linspace(0, 1, columns)[None, :]
    return _to_uint8(image * (1 - strength * (down + across) / 2))


def blur(image, sigma):
    """Apply Gaussian blur, like a photo that is out of focus."""
    return cv2.GaussianBlur(image, (0, 0), sigma)


def low_contrast(image, low, high):
    """Squeeze the 0-255 range into `low`-`high`, like a faded scan."""
    return _to_uint8(low + image / 255 * (high - low))
