"""Reading and writing images."""

from pathlib import Path

import cv2
import numpy as np


def read_gray(path):
    """Return the image at `path` as a 2-D uint8 array (0-255)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")
    # imdecode instead of imread: imread fails on non-English Windows paths.
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE) if data.size else None
    if image is None:
        raise ValueError(f"Not a readable image: {path}")
    return image


def write_image(path, image):
    """Save `image`, creating the parent folder when needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(path.suffix, image)
    if not ok:
        raise ValueError(f"Could not encode image: {path}")
    encoded.tofile(path)
