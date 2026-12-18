"""Experiment 5: evaluate the frozen pipeline on the held-out pages.

The steps and their parameters come only from experiments/final_pipeline.json.
Do not change them after looking at these results. Run from the project folder:
    python -m experiments.exp5_final
"""

import csv
import inspect
import json
import time
from functools import partial
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.filters import median_filter
from dip.illumination import correct_illumination
from dip.intensity import contrast_stretch
from dip.io_utils import read_gray, write_image
from dip.metrics import psnr, ssim
from dip.pipeline import run_pipeline
from experiments.exp2_filters import write_csv

PIPELINE_FILE = Path("experiments/final_pipeline.json")
TEST = Path("data/test")
OUTPUT = Path("outputs/exp5")
REPEATS = 5  # each timing is the median of this many runs
CROP_SIZE = (80, 160)  # rows, columns of a failure crop
RUBRIC_FIELDS = [
    "image", "readability_before", "readability_after", "even_paper_before",
    "even_paper_after", "thin_strokes_after", "notes",
]
FUNCTIONS = {
    "dip.intensity.contrast_stretch": contrast_stretch,
    "dip.filters.median_filter": median_filter,
    "dip.illumination.correct_illumination": correct_illumination,
}


def load_pipeline(path=PIPELINE_FILE):
    """Return the (name, function) steps described by the JSON file.

    Every parameter of a function must be listed, so that no code default can
    change the frozen pipeline without the file showing it.
    """
    steps = []
    for step in json.loads(Path(path).read_text(encoding="utf-8"))["steps"]:
        function = FUNCTIONS[step["function"]]
        expected = list(inspect.signature(function).parameters)[1:]  # all but the image
        if sorted(step["params"]) != sorted(expected):
            raise ValueError(f"{step['name']}: the JSON must give exactly {expected}")
        steps.append((step["name"], partial(function, **step["params"])))
    return steps


def process(image, steps):
    """Return the pipeline output and the median run time in milliseconds."""
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        results = run_pipeline(image, steps)
        times.append(time.perf_counter() - start)
    return results[-1][1], 1000 * float(np.median(times))


def evaluate_degraded(steps):
    """Score every degraded test image against its clean page, before and after."""
    with open(TEST / "degraded/pairs.csv", encoding="utf-8") as file:
        pairs = list(csv.DictReader(file))
    listed = {pair["degraded"] for pair in pairs}
    found = {path.name for path in (TEST / "degraded").glob("*.png")}
    if listed != found or not pairs:
        raise SystemExit("data/test/degraded and its pairs.csv do not match")
    rows = []
    for pair in pairs:
        clean = read_gray(TEST / "clean" / pair["clean"])
        degraded = read_gray(TEST / "degraded" / pair["degraded"])
        result, milliseconds = process(degraded, steps)
        row = {"image": pair["degraded"], "clean": pair["clean"], "damage": pair["type"]}
        for name, score in (("psnr", psnr), ("ssim", ssim)):
            before, after = score(clean, degraded), score(clean, result)
            row.update({f"{name}_before": before, f"{name}_after": after,
                        f"{name}_change": after - before})
        row["time_ms"] = milliseconds
        rows.append(row)
    return rows


def summarise(rows):
    """Mean and standard deviation for each damage type, and over all images."""
    damages = list(dict.fromkeys(row["damage"] for row in rows))
    summary = []
    for damage in [*damages, "all"]:
        group = [r for r in rows if damage in (r["damage"], "all")]
        entry = {"damage": damage, "images": len(group),
                 "psnr_worse": sum(r["psnr_change"] < 0 for r in group),
                 "ssim_worse": sum(r["ssim_change"] < 0 for r in group)}
        for column in [f"{m}_{w}" for m in ("psnr", "ssim") for w in ("before", "after", "change")] + ["time_ms"]:
            values = [r[column] for r in group]
            places = 3 if column.startswith("ssim") else 2
            entry[f"{column}_mean"] = round(float(np.mean(values)), places)
            entry[f"{column}_std"] = round(float(np.std(values)), places)
        summary.append(entry)
    return summary


def markdown_table(summary):
    lines = ["| Damage | Images | PSNR before | PSNR after | PSNR change | SSIM before "
             "| SSIM after | SSIM change | Worse (PSNR / SSIM) | Time (ms) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for row in summary:
        cells = [row["damage"], row["images"]]
        cells += [f"{row[f'{c}_mean']} ± {row[f'{c}_std']}" for c in
                  ("psnr_before", "psnr_after", "psnr_change",
                   "ssim_before", "ssim_after", "ssim_change")]
        cells += [f"{row['psnr_worse']} / {row['ssim_worse']}",
                  f"{row['time_ms_mean']} ± {row['time_ms_std']}"]
        lines.append("| " + " | ".join(str(cell) for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def worst_region(clean, before, after, size=CROP_SIZE):
    """Return the window where the pipeline added the most squared error."""
    clean, before, after = (image.astype(np.float64) for image in (clean, before, after))
    added = (after - clean) ** 2 - (before - clean) ** 2
    rows, columns = (min(s, limit) for s, limit in zip(size, clean.shape))
    totals = cv2.boxFilter(added, -1, (columns, rows), anchor=(0, 0),
                           normalize=False, borderType=cv2.BORDER_CONSTANT)
    totals = totals[:clean.shape[0] - rows + 1, :clean.shape[1] - columns + 1]
    top, left = np.unravel_index(np.argmax(totals), totals.shape)
    return slice(top, top + rows), slice(left, left + columns)


def show(axis, image, title):
    axis.imshow(image, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    axis.set_title(title, fontsize=10)
    axis.axis("off")


def save(figure, path, dpi=130):
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, dpi=dpi)
    plt.close(figure)


def draw_failures(rows, steps):
    """Zoomed crops of the three images whose PSNR changed for the worst."""
    failures = sorted(rows, key=lambda row: row["psnr_change"])[:3]
    for rank, row in enumerate(failures, 1):
        clean = read_gray(TEST / "clean" / row["clean"])
        degraded = read_gray(TEST / "degraded" / row["image"])
        result = run_pipeline(degraded, steps)[-1][1]
        crop = worst_region(clean, degraded, result)
        figure, axes = plt.subplots(1, 3, figsize=(12, 2.8))
        show(axes[0], clean[crop], "clean")
        show(axes[1], degraded[crop], f"degraded ({row['psnr_before']:.2f} dB page)")
        show(axes[2], result[crop], f"output ({row['psnr_after']:.2f} dB page)")
        save(figure, OUTPUT / "failures" / f"{rank}_{Path(row['image']).stem}.png")
    return failures


def save_steps(name, steps):
    """Save every intermediate image of one degraded page."""
    image = read_gray(TEST / "degraded" / name)
    for index, (step, result) in enumerate(run_pipeline(image, steps)):
        write_image(OUTPUT / "steps" / Path(name).stem / f"{index:02d}_{step}.png", result)


def write_rubric(path, names):
    """Create the empty score sheet; never overwrite one that may be filled in."""
    if path.exists():
        print(f"Kept existing {path}")
        return
    write_csv(path, [{**dict.fromkeys(RUBRIC_FIELDS, ""), "image": name} for name in names])


def evaluate_real(steps):
    """Before and after panels for the real pages, which have no reference."""
    pages = sorted((TEST / "real").glob("*.png"))
    if not pages:
        raise SystemExit("No pages in data/test/real")
    rows = []
    for page in pages:
        image = read_gray(page)
        result, milliseconds = process(image, steps)
        figure, axes = plt.subplots(1, 2, figsize=(12, 8))
        show(axes[0], image, f"{page.name}: before")
        show(axes[1], result, "after")
        save(figure, OUTPUT / "real" / page.name, dpi=150)
        rows.append({"image": page.name, "time_ms": round(milliseconds, 1)})
    write_csv(OUTPUT / "real_runtime.csv", rows)
    write_rubric(OUTPUT / "real_rubric.csv", [page.name for page in pages])


def main():
    steps = load_pipeline()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    rows = evaluate_degraded(steps)
    summary = summarise(rows)
    write_csv(OUTPUT / "per_image.csv", rows)
    write_csv(OUTPUT / "summary.csv", summary)
    (OUTPUT / "summary.md").write_text(markdown_table(summary), encoding="utf-8")
    failures = draw_failures(rows, steps)
    first_uneven = min(row["image"] for row in rows if row["damage"] == "uneven")
    save_steps(first_uneven, steps)
    evaluate_real(steps)
    print(markdown_table(summary))
    for row in failures:
        print(f"{row['image']}: PSNR {row['psnr_before']:.2f} -> {row['psnr_after']:.2f}, "
              f"SSIM {row['ssim_before']:.3f} -> {row['ssim_after']:.3f}")


if __name__ == "__main__":
    main()
