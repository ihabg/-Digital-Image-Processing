"""Low-pass and high-pass filtering with the discrete Fourier transform.

Cutoffs are in cycles per pixel. 0 is the constant background and 0.5 is the
finest pattern an image can hold: alternating black and white pixels. A cutoff
of 0.1 keeps patterns that repeat every 10 pixels or more. In an N-pixel wide
spectrum, the cutoff lies cutoff * N points from the centre.
"""

import numpy as np

SHAPES = ("ideal", "gaussian", "butterworth")
PADDING = 64


def magnitude_spectrum(image):
    """Return log(1 + |F|) with the zero frequency moved to the centre.

    The logarithm is needed because the centre is thousands of times stronger
    than the rest and would otherwise be the only visible point.
    """
    return np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(image))))


def transfer_function(size, cutoff, shape="gaussian", kind="low", order=2):
    """Return the centred filter H, from 0 (blocked) to 1 (kept).

    With D the distance from the centre and D0 the cutoff, the low-pass is:
        ideal        1 if D <= D0, else 0     (sharp edge, causes ringing)
        gaussian     exp(-D^2 / (2 D0^2))     (smooth, no ringing)
        butterworth  1 / (1 + (D / D0)^(2 order))   (between the two)
    The high-pass is 1 minus the low-pass.
    """
    if not 0 < cutoff <= 0.5:
        raise ValueError("cutoff must be above 0 and at most 0.5")
    if shape not in SHAPES:
        raise ValueError(f"shape must be one of {SHAPES}")
    if kind not in ("low", "high"):
        raise ValueError("kind must be 'low' or 'high'")
    if order < 1:
        raise ValueError("order must be at least 1")

    down = np.fft.fftshift(np.fft.fftfreq(size[0]))[:, None]
    across = np.fft.fftshift(np.fft.fftfreq(size[1]))[None, :]
    distance = np.hypot(down, across)
    if shape == "ideal":
        low = (distance <= cutoff).astype(float)
    elif shape == "gaussian":
        low = np.exp(-(distance**2) / (2 * cutoff**2))
    else:
        low = 1 / (1 + (distance / cutoff) ** (2 * order))
    return low if kind == "low" else 1 - low


def frequency_filter(image, cutoff, shape="gaussian", kind="low", order=2):
    """Filter a 2-D image and return a float64 image, not rounded or clipped.

    The DFT treats the image as repeating, so the left edge would mix with the
    right one. Mirrored padding prevents that and is cut off at the end.
    """
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2 or image.size == 0:
        raise ValueError("image must be a non-empty 2-D array")
    rows, columns = image.shape
    top, left = min(PADDING, rows - 1), min(PADDING, columns - 1)
    padded = np.pad(image, ((top, top), (left, left)), mode="reflect")

    spectrum = np.fft.fftshift(np.fft.fft2(padded))
    spectrum *= transfer_function(padded.shape, cutoff, shape, kind, order)
    result = np.fft.ifft2(np.fft.ifftshift(spectrum)).real
    return result[top:top + rows, left:left + columns]


def low_pass(image, cutoff, shape="gaussian", order=2):
    """Smooth an image; returns uint8."""
    result = frequency_filter(image, cutoff, shape, "low", order)
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def high_pass(image, cutoff, shape="gaussian", order=2):
    """Keep only edges and fine detail; returns uint8.

    The result has negative values and averages about 0, so 128 is added:
    mid-grey means no detail.
    """
    result = frequency_filter(image, cutoff, shape, "high", order)
    return np.clip(np.rint(result + 128), 0, 255).astype(np.uint8)
