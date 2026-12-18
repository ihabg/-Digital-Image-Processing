"""Spatial filtering: 2-D convolution, mean, Gaussian and median filters.

Boundary handling (`border` argument), shown for the row  a b c d :

    "reflect"    c b | a b c d | c b    (edge pixel not repeated)
    "replicate"  a a | a b c d | d d
    "constant"   v v | a b c d | v v    (v = `fill`, 0 by default)

These match cv2.BORDER_REFLECT_101, BORDER_REPLICATE and BORDER_CONSTANT.
"""

import cv2
import numpy as np

# Our border names mapped to the np.pad mode that implements them.
_PAD_MODES = {"reflect": "reflect", "replicate": "edge", "constant": "constant"}


def convolve2d(image, kernel, border="reflect", fill=0):
    """Convolve a 2-D `image` with an odd-sized 2-D `kernel` using only NumPy.

    Returns a float64 array of the same shape, without rounding or clipping,
    so negative responses (for example from a Laplacian) are kept.
    """
    image = np.asarray(image, dtype=np.float64)
    kernel = np.asarray(kernel, dtype=np.float64)
    if image.ndim != 2 or image.size == 0:
        raise ValueError("image must be a non-empty 2-D array")
    if kernel.ndim != 2 or kernel.shape[0] % 2 == 0 or kernel.shape[1] % 2 == 0:
        raise ValueError("kernel must be 2-D with odd height and width")
    if border not in _PAD_MODES:
        raise ValueError(f"border must be one of {sorted(_PAD_MODES)}")

    pad_y, pad_x = kernel.shape[0] // 2, kernel.shape[1] // 2
    options = {"constant_values": fill} if border == "constant" else {}
    padded = np.pad(
        image, ((pad_y, pad_y), (pad_x, pad_x)), mode=_PAD_MODES[border], **options
    )

    # Convolution is correlation with the kernel rotated by 180 degrees.
    flipped = kernel[::-1, ::-1]
    height, width = image.shape
    result = np.zeros_like(image)
    # Loop over the few kernel weights; NumPy handles all pixels at once.
    for row in range(kernel.shape[0]):
        for col in range(kernel.shape[1]):
            result += flipped[row, col] * padded[row:row + height, col:col + width]
    return result


def _check_size(size, minimum=1):
    if size < minimum or size % 2 == 0:
        raise ValueError(f"size must be an odd integer >= {minimum}, got {size}")


def mean_kernel(size):
    """Return a `size` x `size` averaging kernel that sums to 1."""
    _check_size(size)
    return np.full((size, size), 1.0 / size**2)


def gaussian_kernel(size, sigma=None):
    """Return a `size` x `size` Gaussian kernel that sums to 1.

    With no `sigma`, it is derived from the size by OpenCV's formula. (OpenCV
    itself uses fixed tables for small sizes, so pass `sigma` when comparing.)
    """
    _check_size(size)
    if sigma is None:
        sigma = 0.3 * ((size - 1) * 0.5 - 1) + 0.8
    if sigma <= 0:
        raise ValueError(f"sigma must be positive, got {sigma}")
    offsets = np.arange(size) - size // 2
    profile = np.exp(-(offsets**2) / (2.0 * sigma**2))
    kernel = np.outer(profile, profile)
    return kernel / kernel.sum()


def _same_type(result, image):
    """Round and clip back to uint8 when the input was uint8."""
    if np.asarray(image).dtype == np.uint8:
        return np.clip(np.rint(result), 0, 255).astype(np.uint8)
    return result


def mean_filter(image, size=3, border="reflect"):
    """Smooth `image` with a `size` x `size` mean filter."""
    return _same_type(convolve2d(image, mean_kernel(size), border), image)


def gaussian_filter(image, size=3, sigma=None, border="reflect"):
    """Smooth `image` with a `size` x `size` Gaussian filter."""
    return _same_type(convolve2d(image, gaussian_kernel(size, sigma), border), image)


def median_filter(image, size=3):
    """Apply OpenCV's median filter to a 2-D uint8 image.

    cv2.medianBlur always replicates the edge pixels; it has no border option.
    """
    _check_size(size, minimum=3)
    if image.ndim != 2 or image.dtype != np.uint8:
        raise ValueError("median_filter needs a 2-D uint8 image")
    return cv2.medianBlur(image, size)
