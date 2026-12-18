"""Experiment 4, part 1: choose a correction for uneven lighting.

Uses development images only. Run from the project folder:
    python -m experiments.exp4_lighting
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.illumination import correct_illumination, estimate_background
from dip.intensity import contrast_stretch, gamma_correction
from dip.io_utils import read_gray
from dip.metrics import psnr, ssim

OUTPUT = Path("outputs/exp4_lighting")
CLEAN = Path("data/clean")
DEGRADED = Path("data/degraded")
# A closing window of 1 leaves the ink in, so it shows what the closing adds.
SETTINGS = [(1, 0.01), (9, 0.01), (25, 0.005), (25, 0.01), (25, 0.02), (41, 0.01)]
METHODS = {
    "no change": lambda image: image,
    "gamma 0.5": lambda image: gamma_correction(image, 0.5),
    "stretch 1-99%": lambda image: contrast_stretch(image, 1, 99),
}
for _window, _cutoff in SETTINGS:
    METHODS[f"divide, window {_window}, cutoff {_cutoff}"] = (
        lambda image, window=_window, cutoff=_cutoff:
        correct_illumination(image, window, cutoff)
    )
EXAMPLES = [
    ("Synthetic shadow", "data/degraded/clean_05_uneven.png"),
    ("bad_01", "data/real/bad_01.png"),
    ("bad_04", "data/real/bad_04.png"),
    ("bad_11", "data/real/bad_11.png"),
    ("bad_18", "data/real/bad_18.png"),
]


def measure():
    pages = sorted(CLEAN.glob("*.png"))
    if not pages:
        raise SystemExit(f"No clean pages in {CLEAN}")
    rows = []
    for name, function in METHODS.items():
        scores = []
        for page in pages:
            clean = read_gray(page)
            result = function(read_gray(DEGRADED / f"{page.stem}_uneven.png"))
            scores.append((psnr(clean, result), ssim(clean, result)))
        scores = np.array(scores)
        rows.append({
            "method": name, "images": len(pages),
            "psnr_mean": f"{scores[:, 0].mean():.2f}", "psnr_min": f"{scores[:, 0].min():.2f}",
            "ssim_mean": f"{scores[:, 1].mean():.3f}", "ssim_min": f"{scores[:, 1].min():.3f}",
        })
    return rows


def draw_examples():
    figure, axes = plt.subplots(3, len(EXAMPLES), figsize=(17, 13))
    for (title, path), column in zip(EXAMPLES, axes.T):
        image = read_gray(path)
        panels = [
            (title, image),
            ("estimated background", estimate_background(image)),
            ("corrected", correct_illumination(image)),
        ]
        for (name, panel), axis in zip(panels, column):
            axis.imshow(panel, cmap="gray", vmin=0, vmax=255)
            axis.set_title(name)
            axis.axis("off")
    figure.tight_layout()
    figure.savefig(OUTPUT / "examples.png", dpi=110)
    plt.close(figure)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    summary = measure()
    with open(OUTPUT / "summary.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    for row in summary:
        print(f"{row['method']:<34}" + "".join(f"{v:>9}" for v in list(row.values())[1:]))
    draw_examples()
