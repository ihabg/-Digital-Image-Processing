"""Pixel neighbourhoods and 4-/8-adjacency."""

import cv2
import numpy as np

_STEPS_4 = [(-1, 0), (0, -1), (0, 1), (1, 0)]
_STEPS_DIAGONAL = [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def neighbors(row, column, shape, connectivity):
    """Return the 4- or 8-neighbours of a pixel that lie inside the image."""
    if connectivity not in (4, 8):
        raise ValueError("connectivity must be 4 or 8")
    steps = _STEPS_4 + (_STEPS_DIAGONAL if connectivity == 8 else [])
    return [
        (row + down, column + right)
        for down, right in steps
        if 0 <= row + down < shape[0] and 0 <= column + right < shape[1]
    ]


def are_adjacent(mask, first, second, connectivity):
    """Two pixels are adjacent if both are in the set and they are neighbours.

    `mask` is True for pixels whose value belongs to the chosen set, such as
    the dark values that make up ink.
    """
    return bool(
        mask[first]
        and mask[second]
        and second in neighbors(*first, mask.shape, connectivity)
    )


def count_components(mask, connectivity):
    """Count the separate groups of connected True pixels."""
    if connectivity not in (4, 8):
        raise ValueError("connectivity must be 4 or 8")
    count, _ = cv2.connectedComponents(mask.astype(np.uint8), connectivity=connectivity)
    return count - 1  # do not count the background
