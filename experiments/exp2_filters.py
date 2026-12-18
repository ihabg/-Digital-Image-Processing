"""Experiment 2: mean, median and Gaussian filtering on two noise types.

Uses development images only. Run from the project folder:
    python -m experiments.exp2_filters
"""

import csv
import time
from collections import defaultdict
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.filters import gaussian_filter, mean_filter, median_filter
from dip.io_utils import read_gray
from dip.metrics import psnr, ssim

CLEAN = Path("data/clean")
DEGRADED = Path("data/degraded")
OUTPUT = Path("outputs/exp2")
NOISES = ["gaussian", "saltpepper"]
SIZES = [3, 5, 7]
# Default settings: reflect borders, Gaussian sigma derived from the size.
FILTERS = {"mean": mean_filter, "median": median_filter, "gaussian": gaussian_filter}
REPEATS = 3  # each timing is the median of this many runs
# A small fragment of one development page (table lines and one line of text),
# enlarged in the figures. Whole pages are never put in a figure.
EXAMPLE_PAGE = "clean_05"
CROP = (slice(540, 625), slice(58, 298))  # rows, columns


def gradient_magnitude(image):
    """Sobel edge strength at every pixel."""
    across = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
    down = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
    return np.hypot(across, down)


def edge_score(clean, result):
    """Correlation between the edge maps: 1 means the same edges as the clean page."""
    return float(np.corrcoef(
        gradient_magnitude(clean).ravel(), gradient_magnitude(result).ravel()
    )[0, 1])


def timed(function, image, size):
    """Return the filtered image and the median run time in milliseconds."""
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        result = function(image, size)
        times.append(time.perf_counter() - start)
    return result, 1000 * float(np.median(times))


def scores(clean, result):
    return {
        "psnr": psnr(clean, result),
        "ssim": ssim(clean, result),
        "edge": edge_score(clean, result),
    }


def measure():
    """Return one row per page, noise type, method and size."""
    pages = sorted(CLEAN.glob("*.png"))
    if not pages:
        raise SystemExit(f"No clean pages in {CLEAN}")
    rows = []
    for page in pages:
        clean = read_gray(page)
        for noise in NOISES:
            noisy = read_gray(DEGRADED / f"{page.stem}_{noise}.png")
            key = {"noise": noise, "image": page.name}
            rows.append({**key, "method": "no filter", "size": "",
                         **scores(clean, noisy), "time_ms": ""})
            for method, function in FILTERS.items():
                for size in SIZES:
                    result, milliseconds = timed(function, noisy, size)
                    rows.append({**key, "method": method, "size": size,
                                 **scores(clean, result), "time_ms": milliseconds})
    return rows


def summarise(rows):
    """Average every setting over the pages."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["noise"], row["method"], row["size"]].append(row)

    def mean(group, column):
        return np.mean([row[column] for row in group])

    return [
        {
            "noise": noise, "method": method, "size": size, "images": len(group),
            "psnr": f"{mean(group, 'psnr'):.2f}",
            "ssim": f"{mean(group, 'ssim'):.3f}",
            "edge": f"{mean(group, 'edge'):.3f}",
            "time_ms": "" if method == "no filter" else f"{mean(group, 'time_ms'):.1f}",
        }
        for (noise, method, size), group in sorted(
            groups.items(), key=lambda item: NOISES.index(item[0][0])
        )
    ]


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def markdown_table(summary):
    lines = ["| Noise | Filter | Size | PSNR (dB) | SSIM | Edge | Time (ms) |",
             "|---|---|---|---|---|---|---|"]
    for row in summary:
        lines.append(
            f"| {row['noise']} | {row['method']} | {row['size'] or '-'} | {row['psnr']} "
            f"| {row['ssim']} | {row['edge']} | {row['time_ms'] or '-'} |"
        )
    return "\n".join(lines) + "\n"


def draw_figure(noise):
    """One row per filter and one column per size, beside the clean and noisy crops."""
    clean = read_gray(CLEAN / f"{EXAMPLE_PAGE}.png")
    noisy = read_gray(DEGRADED / f"{EXAMPLE_PAGE}_{noise}.png")
    figure, axes = plt.subplots(len(FILTERS), len(SIZES) + 2, figsize=(15, 4.6))
    for (method, function), line in zip(FILTERS.items(), axes):
        panels = [("clean", clean), (f"{noise} noise", noisy)]
        panels += [(f"{method} {size}x{size}", function(noisy, size)) for size in SIZES]
        for (title, image), axis in zip(panels, line):
            axis.imshow(image[CROP], cmap="gray", vmin=0, vmax=255,
                        interpolation="nearest")
            axis.set_title(title, fontsize=11)
            axis.axis("off")
    figure.tight_layout()
    figure.savefig(OUTPUT / f"{noise}.png", dpi=110)
    plt.close(figure)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = measure()
    summary = summarise(results)
    write_csv(OUTPUT / "per_image.csv", results)
    write_csv(OUTPUT / "summary.csv", summary)
    (OUTPUT / "summary.md").write_text(markdown_table(summary), encoding="utf-8")
    for noise_type in NOISES:
        draw_figure(noise_type)
    print(markdown_table(summary))
