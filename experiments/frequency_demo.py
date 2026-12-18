"""Spectra, the effect of the cutoff, and ringing, on development pages.

Run from the project folder:  python -m experiments.frequency_demo
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.frequency import (
    SHAPES,
    frequency_filter,
    high_pass,
    low_pass,
    magnitude_spectrum,
    transfer_function,
)
from dip.io_utils import read_gray

OUTPUT = Path("outputs/frequency")
CLEAN = "data/clean/clean_05.png"
PAGES = [
    ("Clean", CLEAN),
    ("Gaussian noise", "data/degraded/clean_05_gaussian.png"),
    ("Salt and pepper", "data/degraded/clean_05_saltpepper.png"),
    ("Blur", "data/degraded/clean_05_blur.png"),
    ("Uneven lighting", "data/degraded/clean_05_uneven.png"),
]
CUTOFFS = [0.05, 0.1, 0.2]
CROP = np.s_[180:330, 50:290]
COLORS = {"ideal": "#257de0", "gaussian": "#f47230", "butterworth": "#00b894"}


def show(axis, image, title, high=255):
    axis.imshow(image, cmap="gray", vmin=0, vmax=high)
    axis.set_title(title)
    axis.axis("off")


def save(figure, name):
    figure.tight_layout()
    figure.savefig(OUTPUT / name, dpi=130)
    plt.close(figure)


def draw_spectra():
    """Show each page above its centred magnitude spectrum, on one scale."""
    figure, axes = plt.subplots(2, len(PAGES), figsize=(18, 8.5))
    images = [read_gray(path) for _, path in PAGES]
    spectra = [magnitude_spectrum(image) for image in images]
    top = max(spectrum.max() for spectrum in spectra)
    for (title, _), image, spectrum, column in zip(PAGES, images, spectra, axes.T):
        show(column[0], image, title)
        show(column[1], spectrum, "log magnitude, 0 at centre", top)
    save(figure, "spectra.png")


def draw_steps():
    """Show how one ideal low-pass filter works, from spectrum to result."""
    image = read_gray(CLEAN)
    spectrum = magnitude_spectrum(image)
    mask = transfer_function(image.shape, 0.1, "ideal")
    figure, axes = plt.subplots(1, 5, figsize=(18, 4.8))
    show(axes[0], image, "1. Image")
    show(axes[1], spectrum, "2. Spectrum", spectrum.max())
    show(axes[2], mask, "3. Ideal low-pass, cutoff 0.1", 1)
    show(axes[3], spectrum * mask, "4. What is kept", spectrum.max())
    show(axes[4], low_pass(image, 0.1, "ideal"), "5. Result")
    save(figure, "steps.png")


def draw_cutoffs(function, name):
    image = read_gray(CLEAN)
    figure, axes = plt.subplots(len(CUTOFFS), len(SHAPES), figsize=(15, 10))
    for cutoff, line in zip(CUTOFFS, axes):
        for shape, axis in zip(SHAPES, line):
            show(axis, function(image, cutoff, shape)[CROP], f"{shape}, cutoff {cutoff}")
    save(figure, name)


def draw_ringing():
    """Filter a sharp black-to-white edge and plot one row across it."""
    edge = np.zeros((100, 200))
    edge[:, 100:] = 200
    figure, axis = plt.subplots(figsize=(8, 4.5))
    position = np.arange(-30, 31)
    axis.step(position, edge[50, 70:131], where="mid", color="#999999", label="original edge")
    print("\nEdge from 0 to 200, cutoff 0.1: highest value reached")
    for shape in SHAPES:
        row = frequency_filter(edge, 0.1, shape)[50]
        axis.plot(position, row[70:131], color=COLORS[shape], linewidth=2, label=shape)
        print(f"  {shape:<12} {row.max():.1f}  (overshoot {(row.max() - 200) / 2:.1f}%)")
    axis.set_xlabel("Distance from the edge (pixels)")
    axis.set_ylabel("Grey level")
    axis.set_title("Low-pass at cutoff 0.1: ripples beside an edge are ringing")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False)
    save(figure, "ringing.png")


def print_detail_kept():
    """Share of the variation around the mean that each low-pass filter keeps."""
    image = read_gray(CLEAN)
    print("Variance kept by a low-pass filter on the clean page (%)")
    print(f"  {'cutoff':<8}" + "".join(f"{shape:>13}" for shape in SHAPES))
    for cutoff in CUTOFFS:
        kept = [100 * frequency_filter(image, cutoff, s).var() / image.var() for s in SHAPES]
        print(f"  {cutoff:<8}" + "".join(f"{value:>13.1f}" for value in kept))


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    draw_spectra()
    draw_steps()
    draw_cutoffs(low_pass, "low_pass.png")
    draw_cutoffs(high_pass, "high_pass.png")
    print_detail_kept()
    draw_ringing()
