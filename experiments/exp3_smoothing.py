"""Experiment 3: frequency-domain versus spatial smoothing.

Uses development images only. Run from the project folder:
    python -m experiments.exp3_smoothing

Cutoffs are in cycles per pixel (0.5 is the finest pattern an image can hold).
A frequency Gaussian exp(-D^2 / (2 D0^2)) corresponds, for continuous signals,
to a spatial Gaussian with sigma = 1 / (2 pi D0) pixels. Both filters here mirror
the image at its borders without repeating the edge pixel ("reflect").
"""

import math
import time
from collections import defaultdict
from functools import partial
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.filters import convolve2d, gaussian_filter, gaussian_kernel, mean_filter, mean_kernel
from dip.frequency import SHAPES, frequency_filter, low_pass, magnitude_spectrum
from dip.io_utils import read_gray
from experiments.exp2_filters import CLEAN, DEGRADED, EXAMPLE_PAGE, NOISES, scores, write_csv

OUTPUT = Path("outputs/exp3")
CUTOFFS = [0.05, 0.1, 0.2, 0.3]
METHODS = [*SHAPES, "spatial gaussian", "spatial mean"]
REPEATS = 5  # each timing is the median of this many runs
ORDER = 2  # butterworth
STEP_LOW, STEP_HIGH = 50, 200  # away from 0 and 255, so nothing is clipped
# Text strokes of one development page, enlarged in the ringing figure.
TEXT_CROP = np.s_[545:595, 58:178]
STYLES = {  # colour, marker, line style
    "ideal": ("#257de0", "o", "-"),
    "gaussian": ("#f47230", "s", "-"),
    "butterworth": ("#00b894", "^", "-"),
    "spatial gaussian": ("#f2a600", "D", "--"),
    "spatial mean": ("#ee7fac", "v", ":"),
}


def matched_sigma(cutoff):
    """Spatial standard deviation equivalent to a frequency Gaussian cutoff."""
    return 1 / (2 * math.pi * cutoff)


def gaussian_size(cutoff):
    """Smallest odd kernel size of at least 6 sigma + 1 (3 sigma on each side)."""
    size = math.ceil(6 * matched_sigma(cutoff) + 1)
    return size if size % 2 else size + 1


def mean_size(cutoff):
    """Odd box size, at least 3, whose spread is closest to the Gaussian's.

    A box of width k has variance (k^2 - 1) / 12, so k = sqrt(12 sigma^2 + 1).
    """
    width = math.sqrt(12 * matched_sigma(cutoff) ** 2 + 1)
    return max(3, 2 * round((width - 1) / 2) + 1)


def kernel_size(method, cutoff):
    """Spatial kernel size, or "" for the frequency filters."""
    if method == "spatial gaussian":
        return gaussian_size(cutoff)
    if method == "spatial mean":
        return mean_size(cutoff)
    return ""


def smoother(method, cutoff):
    """Return the uint8-to-uint8 function for one method and cutoff."""
    if method == "spatial gaussian":
        return partial(gaussian_filter, size=gaussian_size(cutoff), sigma=matched_sigma(cutoff))
    if method == "spatial mean":
        return partial(mean_filter, size=mean_size(cutoff))
    return partial(low_pass, cutoff=cutoff, shape=method, order=ORDER)


def float_smoother(method, cutoff):
    """The same filter without rounding or clipping, for measuring ringing."""
    if method == "spatial gaussian":
        kernel = gaussian_kernel(gaussian_size(cutoff), matched_sigma(cutoff))
        return partial(convolve2d, kernel=kernel)
    if method == "spatial mean":
        return partial(convolve2d, kernel=mean_kernel(mean_size(cutoff)))
    return partial(frequency_filter, cutoff=cutoff, shape=method, order=ORDER)


def step_profile(function):
    """Filter a vertical step edge and return one row of the result."""
    step = np.full((64, 512), STEP_LOW, dtype=np.float64)
    step[:, 256:] = STEP_HIGH
    return function(step)[32]


def ringing(function):
    """Return (overshoot in % of the step, ripple width in pixels).

    Overshoot is how far the bright side rises above its true level. Ripple width
    runs from where the output first passes that level to the last pixel, within
    200 pixels of the edge, still more than 1% of the step away from it.
    """
    bright = step_profile(function)[256:456]
    height = STEP_HIGH - STEP_LOW
    overshoot = max(0.0, float(bright.max()) - STEP_HIGH) / height * 100
    above = np.nonzero(bright > STEP_HIGH + 1e-6)[0]
    off = np.nonzero(np.abs(bright - STEP_HIGH) > 0.01 * height)[0]
    if above.size == 0 or off.size == 0 or off[-1] < above[0]:
        return overshoot, 0
    return overshoot, int(off[-1] - above[0] + 1)


def timed(function, image):
    """Return the filtered image and the median run time in milliseconds."""
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        result = function(image)
        times.append(time.perf_counter() - start)
    return result, 1000 * float(np.median(times))


def measure():
    """Return one row per page, noise type, method and cutoff."""
    pages = sorted(CLEAN.glob("*.png"))
    if not pages:
        raise SystemExit(f"No clean pages in {CLEAN}")
    rows = []
    for page in pages:
        clean = read_gray(page)
        for noise in NOISES:
            noisy = read_gray(DEGRADED / f"{page.stem}_{noise}.png")
            key = {"noise": noise, "image": page.name}
            rows.append({**key, "method": "no filter", "cutoff": "", "kernel": "",
                         **scores(clean, noisy), "time_ms": ""})
            for cutoff in CUTOFFS:
                for method in METHODS:
                    result, milliseconds = timed(smoother(method, cutoff), noisy)
                    rows.append({**key, "method": method, "cutoff": cutoff,
                                 "kernel": kernel_size(method, cutoff),
                                 **scores(clean, result), "time_ms": milliseconds})
        print(f"measured {page.name}", flush=True)
    return rows


def summarise(rows):
    """Mean and standard deviation of every setting over the pages."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["noise"], row["method"], row["cutoff"], row["kernel"]].append(row)
    summary = []
    for (noise, method, cutoff, kernel), group in groups.items():
        entry = {"noise": noise, "method": method, "cutoff": cutoff, "kernel": kernel,
                 "images": len(group)}
        for column, places in [("psnr", 2), ("ssim", 3), ("edge", 3), ("time_ms", 1)]:
            values = [row[column] for row in group if row[column] != ""]
            entry[f"{column}_mean"] = round(float(np.mean(values)), places) if values else ""
            entry[f"{column}_std"] = round(float(np.std(values)), places) if values else ""
        summary.append(entry)
    return sorted(summary, key=lambda row: NOISES.index(row["noise"]))


def ringing_table():
    return [
        {"method": method, "cutoff": cutoff, "kernel": kernel_size(method, cutoff),
         "overshoot_percent": round(overshoot, 2), "ripple_width_px": width}
        for method in METHODS
        for cutoff in CUTOFFS
        for overshoot, width in [ringing(float_smoother(method, cutoff))]
    ]


def markdown_table(summary, edges):
    overshoot = {(r["method"], r["cutoff"]): r for r in edges}
    lines = ["| Noise | Filter | Cutoff | Kernel | PSNR (dB) | SSIM | Edge | Time (ms) "
             "| Overshoot (%) | Ripple (px) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for row in summary:
        cells = [row["noise"], row["method"], row["cutoff"] or "-", row["kernel"] or "-"]
        for column in ["psnr", "ssim", "edge", "time_ms"]:
            mean, std = row[f"{column}_mean"], row[f"{column}_std"]
            cells.append("-" if mean == "" else f"{mean} ± {std}")
        edge = overshoot.get((row["method"], row["cutoff"]))
        cells += [edge["overshoot_percent"], edge["ripple_width_px"]] if edge else ["-", "-"]
        lines.append("| " + " | ".join(str(cell) for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def line(axis, method, x, y):
    color, marker, style = STYLES[method]
    axis.plot(x, y, color=color, marker=marker, linestyle=style, label=method,
              linewidth=2, markersize=8,
              markerfacecolor="none" if method == "spatial gaussian" else color)


def finish(axis, ylabel):
    axis.set_xlabel("Cutoff (cycles per pixel)")
    axis.set_ylabel(ylabel)
    axis.set_xticks(CUTOFFS)
    axis.grid(color="#dddddd", linewidth=0.5)
    axis.spines[["top", "right"]].set_visible(False)


def save(figure, name, top=1.0):
    figure.tight_layout(rect=(0, 0, 1, top))
    figure.savefig(OUTPUT / name, dpi=120)
    plt.close(figure)


def draw_quality(summary):
    lookup = {(r["noise"], r["method"], r["cutoff"]): r for r in summary}
    figure, axes = plt.subplots(2, len(NOISES), figsize=(11, 8), sharey="row")
    for column, noise in enumerate(NOISES):
        for row, (score, label) in enumerate([("psnr", "Mean PSNR (dB)"), ("ssim", "Mean SSIM")]):
            axis = axes[row, column]
            for method in METHODS:
                line(axis, method, CUTOFFS,
                     [lookup[noise, method, c][f"{score}_mean"] for c in CUTOFFS])
            axis.axhline(lookup[noise, "no filter", ""][f"{score}_mean"],
                         color="#666666", linewidth=1, label="no filter")
            axis.set_title(f"{noise} noise")
            finish(axis, label)
    figure.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center", ncol=6)
    save(figure, "quality_vs_cutoff.png", top=0.95)


def draw_runtime(rows):
    figure, axis = plt.subplots(figsize=(8, 5))
    for method in METHODS:
        line(axis, method, CUTOFFS, [
            np.mean([r["time_ms"] for r in rows if (r["method"], r["cutoff"]) == (method, c)])
            for c in CUTOFFS
        ])
    axis.set_yscale("log")
    finish(axis, "Mean run time per page (ms, log scale)")
    axis.legend()
    save(figure, "runtime.png")


def draw_spectrum():
    """Centred log magnitude spectrum of one noisy page, before and after."""
    noisy = read_gray(DEGRADED / f"{EXAMPLE_PAGE}_gaussian.png")
    panels = [("before: gaussian noise", noisy)]
    panels += [(f"{method}, cutoff 0.1", smoother(method, 0.1)(noisy)) for method in METHODS]
    spectra = [magnitude_spectrum(image) for _, image in panels]
    top = max(spectrum.max() for spectrum in spectra)
    figure, axes = plt.subplots(2, 3, figsize=(11, 9))
    for (title, _), spectrum, axis in zip(panels, spectra, axes.ravel()):
        shown = axis.imshow(spectrum, cmap="gray", vmin=0, vmax=top,
                            extent=(-0.5, 0.5, 0.5, -0.5))
        axis.set_title(title)
    figure.tight_layout()
    figure.colorbar(shown, ax=axes, shrink=0.7, label="log(1 + |F|)")
    figure.savefig(OUTPUT / "spectrum.png", dpi=110)
    plt.close(figure)


def draw_step():
    figure, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True, sharey=True)
    for cutoff, axis in zip(CUTOFFS, axes.ravel()):
        for method in METHODS:
            color, _, style = STYLES[method]
            axis.plot(np.arange(-30, 31), step_profile(float_smoother(method, cutoff))[226:287],
                      color=color, linestyle=style, linewidth=2, label=method)
        axis.set_title(f"cutoff {cutoff}")
        axis.set_xlabel("Pixels from the edge")
        axis.set_ylabel("Grey level")
        axis.grid(color="#dddddd", linewidth=0.5)
    figure.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center", ncol=5)
    save(figure, "ringing_step.png", top=0.95)


def draw_text_crops():
    """The clean page filtered, so that any ripple comes from the filter alone."""
    clean = read_gray(CLEAN / f"{EXAMPLE_PAGE}.png")
    figure, axes = plt.subplots(len(CUTOFFS), len(METHODS) + 1, figsize=(16, 5.6))
    for cutoff, row in zip(CUTOFFS, axes):
        panels = [(f"clean (row: {cutoff})", clean)]
        panels += [(method, smoother(method, cutoff)(clean)) for method in METHODS]
        for (title, image), axis in zip(panels, row):
            axis.imshow(image[TEXT_CROP], cmap="gray", vmin=0, vmax=255,
                        interpolation="nearest")
            axis.set_title(title, fontsize=10)
            axis.axis("off")
    save(figure, "ringing_text.png")


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = measure()
    summary = summarise(results)
    edges = ringing_table()
    write_csv(OUTPUT / "per_image.csv", results)
    write_csv(OUTPUT / "summary.csv", summary)
    write_csv(OUTPUT / "ringing.csv", edges)
    (OUTPUT / "summary.md").write_text(markdown_table(summary, edges), encoding="utf-8")
    draw_quality(summary)
    draw_runtime(results)
    draw_spectrum()
    draw_step()
    draw_text_crops()
    print(markdown_table(summary, edges))
