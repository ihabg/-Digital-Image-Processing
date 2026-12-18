"""Experiment 1: intensity transformations versus histogram equalization.

Uses development images only. Run from the project folder:
    python -m experiments.exp1_intensity
"""

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.intensity import contrast_stretch, equalize_histogram, gamma_correction
from dip.io_utils import read_gray
from dip.metrics import psnr, ssim

OUTPUT = Path("outputs/exp1")
PROBLEMS = ["lowcontrast", "uneven"]
METHODS = {
    "no change": lambda image: image,
    "gamma 0.5": lambda image: gamma_correction(image, 0.5),
    "gamma 1.5": lambda image: gamma_correction(image, 1.5),
    "gamma 2.5": lambda image: gamma_correction(image, 2.5),
    "stretch 1-99%": lambda image: contrast_stretch(image, 1, 99),
    "equalization": equalize_histogram,
}
EXAMPLES = [
    ("Low contrast", "data/degraded/clean_05_lowcontrast.png"),
    ("Uneven lighting", "data/degraded/clean_05_uneven.png"),
    ("Real: bad_01", "data/real/bad_01.png"),
    ("Real: bad_18", "data/real/bad_18.png"),
    ("Already clean", "data/clean/clean_05.png"),
]


def measure():
    """Return one row per image, problem and method."""
    rows = []
    with open("data/degraded/pairs.csv", encoding="utf-8") as file:
        pairs = [pair for pair in csv.DictReader(file) if pair["type"] in PROBLEMS]
    for pair in pairs:
        clean = read_gray(Path("data/clean") / pair["clean"])
        degraded = read_gray(Path("data/degraded") / pair["degraded"])
        for method, function in METHODS.items():
            result = function(degraded)
            rows.append({
                "problem": pair["type"], "image": pair["clean"], "method": method,
                "psnr": psnr(clean, result), "ssim": ssim(clean, result),
            })
    return rows


def summarise(rows):
    """Average each method, and count the pages it made worse than no change."""
    before = {(r["problem"], r["image"]): r for r in rows if r["method"] == "no change"}
    groups = defaultdict(list)
    for row in rows:
        groups[row["problem"], row["method"]].append(row)
    summary = []
    for (problem, method), group in groups.items():
        worse = {
            score: sum(r[score] < before[problem, r["image"]][score] for r in group)
            for score in ("psnr", "ssim")
        }
        summary.append({
            "problem": problem, "method": method, "images": len(group),
            "psnr_mean": round(np.mean([r["psnr"] for r in group]), 2),
            "psnr_std": round(np.std([r["psnr"] for r in group]), 2),
            "ssim_mean": round(np.mean([r["ssim"] for r in group]), 3),
            "psnr_worse": worse["psnr"], "ssim_worse": worse["ssim"],
        })
    return summary


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def draw_examples():
    figure, axes = plt.subplots(len(EXAMPLES), len(METHODS), figsize=(19, 20))
    for (title, path), line in zip(EXAMPLES, axes):
        image = read_gray(path)
        for (method, function), axis in zip(METHODS.items(), line):
            axis.imshow(function(image), cmap="gray", vmin=0, vmax=255)
            axis.set_title(f"{title}\n{method}", fontsize=10)
            axis.axis("off")
    figure.tight_layout()
    figure.savefig(OUTPUT / "examples.png", dpi=110)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = measure()
    summary = summarise(results)
    write_csv(OUTPUT / "per_image.csv", results)
    write_csv(OUTPUT / "summary.csv", summary)
    draw_examples()
    for row in summary:
        print("".join(f"{str(value):<15}" for value in row.values()))
