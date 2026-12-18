"""Full-reference quality metrics for grayscale images: PSNR and SSIM."""

import numpy as np

WINDOW_SIZE = 11
SIGMA = 1.5
K1 = 0.01
K2 = 0.03


def _prepare(ref, img, data_range):
    """Check the arguments and return both images as float64."""
    ref, img = np.asarray(ref), np.asarray(img)
    if ref.shape != img.shape:
        raise ValueError(f"Image shapes differ: {ref.shape} and {img.shape}")
    if ref.ndim != 2 or ref.size == 0:
        raise ValueError("Images must be non-empty 2-D (grayscale) arrays")
    if np.iscomplexobj(ref) or np.iscomplexobj(img):
        raise ValueError("Images must be real-valued")
    if not (np.isfinite(data_range) and data_range > 0):
        raise ValueError(f"data_range must be positive, got {data_range}")
    # Convert before any arithmetic: uint8 subtraction would wrap around.
    ref, img = ref.astype(np.float64), img.astype(np.float64)
    if not (np.isfinite(ref).all() and np.isfinite(img).all()):
        raise ValueError("Images must not contain NaN or infinity")
    return ref, img


def psnr(ref, img, data_range=255):
    """Peak signal-to-noise ratio in dB; infinity for identical images."""
    ref, img = _prepare(ref, img, data_range)
    mse = np.mean((ref - img) ** 2)
    if mse == 0:
        return float("inf")
    return float(10 * np.log10(data_range**2 / mse))


def _gaussian_window():
    """Return the 1-D Gaussian weights, summing to 1."""
    offsets = np.arange(WINDOW_SIZE) - WINDOW_SIZE // 2
    weights = np.exp(-(offsets**2) / (2 * SIGMA**2))
    return weights / weights.sum()


def _local_mean(image, weights):
    """Gaussian-weighted mean of every window that lies fully inside `image`.

    A 2-D Gaussian is separable, so filter the rows and then the columns.
    """
    for axis in (0, 1):
        windows = np.lib.stride_tricks.sliding_window_view(
            image, WINDOW_SIZE, axis=axis
        )
        image = windows @ weights
    return image


def ssim(ref, img, data_range=255):
    """Mean structural similarity over all 11x11 Gaussian windows.

    Only windows fully inside the image are used, so no padding is involved and
    both sides must be at least 11 pixels.
    """
    ref, img = _prepare(ref, img, data_range)
    if min(ref.shape) < WINDOW_SIZE:
        raise ValueError(
            f"SSIM needs images of at least {WINDOW_SIZE}x{WINDOW_SIZE}, got {ref.shape}"
        )
    weights = _gaussian_window()
    mean_ref = _local_mean(ref, weights)
    mean_img = _local_mean(img, weights)
    # Weighted (population) variance and covariance: E[xy] - E[x]E[y].
    var_ref = _local_mean(ref * ref, weights) - mean_ref * mean_ref
    var_img = _local_mean(img * img, weights) - mean_img * mean_img
    covariance = _local_mean(ref * img, weights) - mean_ref * mean_img

    c1 = (K1 * data_range) ** 2
    c2 = (K2 * data_range) ** 2
    numerator = (2 * mean_ref * mean_img + c1) * (2 * covariance + c2)
    denominator = (mean_ref**2 + mean_img**2 + c1) * (var_ref + var_img + c2)
    return float(np.mean(numerator / denominator))
