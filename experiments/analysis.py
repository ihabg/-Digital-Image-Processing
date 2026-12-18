"""Histograms, intensity ranges, neighbourhoods and adjacency on sample pages.

Run from the project folder:  python -m experiments.analysis
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.intensity import histogram
from dip.io_utils import read_gray
from dip.neighborhood import are_adjacent, count_components, neighbors

OUTPUT = Path("outputs/analysis")
PAGES = [
    ("Clean page", "data/clean/clean_05.png"),
    ("Low contrast", "data/degraded/clean_05_lowcontrast.png"),
    ("Uneven lighting", "data/degraded/clean_05_uneven.png"),
    ("Real bad page", "data/real/bad_01.png"),
]
INK_LIMIT = 128  # pixels darker than this count as ink
BLUE = "#257de0"


def find_diagonal_pair(ink):
    """Return two ink pixels that touch only at a corner, or None."""
    found = ink[:-1, :-1] & ink[1:, 1:] & ~ink[:-1, 1:] & ~ink[1:, :-1]
    found[:3], found[-3:], found[:, :3], found[:, -3:] = False, False, False, False
    rows, columns = np.nonzero(found)
    if len(rows) == 0:
        return None
    row, column = int(rows[0]), int(columns[0])
    return (row, column), (row + 1, column + 1)


def analyse_histograms():
    figure, axes = plt.subplots(2, len(PAGES), figsize=(15, 7.5))
    rows = []
    for (title, path), (top, bottom) in zip(PAGES, axes.T):
        image = read_gray(path)
        counts = histogram(image)
        low, high = np.percentile(image, [1, 99])
        rows.append([
            Path(path).name, image.min(), image.max(), round(low), round(high),
            round(image.mean(), 1), round(image.std(), 1), np.count_nonzero(counts),
        ])
        top.imshow(image, cmap="gray", vmin=0, vmax=255)
        top.set_title(title)
        top.axis("off")
        bottom.fill_between(range(256), 100 * counts / image.size, step="mid", color=BLUE)
        bottom.set_yscale("log")
        bottom.set_ylim(0.001, 100)
        bottom.set_xlim(0, 255)
        bottom.set_xlabel("Grey level (0 black, 255 white)")
        bottom.spines[["top", "right"]].set_visible(False)
    axes[1, 0].set_ylabel("Share of pixels (%, log scale)")
    figure.tight_layout()
    figure.savefig(OUTPUT / "histograms.png", dpi=150)

    header = ["image", "min", "max", "p1", "p99", "mean", "std", "levels_used"]
    with open(OUTPUT / "intensity_ranges.csv", "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([header, *rows])
    for row in [header, *rows]:
        print("".join(f"{str(value):>13}" if i else f"{value:<28}" for i, value in enumerate(row)))


def analyse_adjacency():
    image = read_gray(PAGES[0][1])
    ink = image < INK_LIMIT
    pair = find_diagonal_pair(ink)
    if pair is None:
        raise SystemExit("No diagonal ink pair found; choose another page")
    first, second = pair
    row, column = first
    print(f"\nInk is every pixel below {INK_LIMIT}. p = {first}, q = {second}")
    print("7x7 values around p:")
    print(image[row - 3:row + 4, column - 3:column + 4])
    for connectivity in (4, 8):
        values = [int(image[n]) for n in neighbors(row, column, image.shape, connectivity)]
        print(
            f"{connectivity}-neighbours of p: {values}; "
            f"p and q adjacent: {are_adjacent(ink, first, second, connectivity)}; "
            f"ink groups on the page: {count_components(ink, connectivity)}"
        )

    patch = image[row - 3:row + 4, column - 3:column + 4]
    figure, axis = plt.subplots(figsize=(5, 5))
    axis.imshow(patch, cmap="gray", vmin=0, vmax=255)
    for (y, x), value in np.ndenumerate(patch):
        name = {(3, 3): "p\n", (4, 4): "q\n"}.get((y, x), "")
        axis.text(x, y, f"{name}{value}", ha="center", va="center",
                  color="white" if value < 128 else "black")
    axis.set_title("p and q touch only at a corner:\n8-adjacent, not 4-adjacent")
    axis.set_xticks([])
    axis.set_yticks([])
    figure.tight_layout()
    figure.savefig(OUTPUT / "adjacency.png", dpi=150)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    analyse_histograms()
    analyse_adjacency()
