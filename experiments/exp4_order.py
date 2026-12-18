"""Experiment 4, part 2: does the order of the processing steps matter?

Every development page gets two problems at once, then goes through the same three
steps in all six orders. The orders with the best denoiser are then checked on clean
pages and pages with one problem. It takes a few minutes. Run from the project folder:
    python -m experiments.exp4_order
"""

import csv
from itertools import permutations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dip.degrade import (
    gaussian_noise,
    low_contrast,
    salt_pepper_noise,
    uneven_illumination,
)
from dip.filters import gaussian_filter, median_filter
from dip.illumination import correct_illumination
from dip.intensity import contrast_stretch
from dip.io_utils import read_gray
from dip.metrics import psnr, ssim
from experiments.exp2_filters import edge_score
from make_degraded import make_rng

OUTPUT = Path("outputs/exp4_order")
CLEAN = Path("data/clean")
DEGRADED = Path("data/degraded")
BEST_DENOISER = "median 3"
ORDERS = list(permutations(["denoise", "flatten", "stretch"]))
FIGURE_ORDERS = [
    ("denoise", "flatten", "stretch"),
    ("stretch", "denoise", "flatten"),
    ("flatten", "stretch", "denoise"),
]
# The light changes before the camera adds noise, so noise comes second.
LIGHT = {
    "shadow": lambda image: uneven_illumination(image, 0.7),
    "low contrast": lambda image: low_contrast(image, 100, 170),
}
NOISE = {
    "gaussian": lambda image, rng: gaussian_noise(image, 10, rng),
    "salt-pepper": lambda image, rng: salt_pepper_noise(image, 0.05, rng),
}
DENOISERS = {
    "median 3": lambda image: median_filter(image, 3),
    "gaussian 3": lambda image: gaussian_filter(image, 3),
    "gaussian 5": lambda image: gaussian_filter(image, 5),
}
ENHANCERS = {"flatten": correct_illumination, "stretch": contrast_stretch}


def degrade(clean, light, noise, name):
    rng = make_rng(0, f"{name}_{light}_{noise}")
    return NOISE[noise](LIGHT[light](clean), rng)


def run(image, order, denoiser):
    for step in order:
        image = DENOISERS[denoiser](image) if step == "denoise" else ENHANCERS[step](image)
    return image


def all_settings():
    """Every order with every denoiser, plus the untouched and no-denoise cases."""
    yield "nothing", (), ""
    yield "no denoising", ("flatten", "stretch"), ""
    for denoiser in DENOISERS:
        for order in ORDERS:
            yield denoiser, order, denoiser


def measure():
    pages = sorted(CLEAN.glob("*.png"))
    if not pages:
        raise SystemExit(f"No clean pages in {CLEAN}")
    rows = []
    for page in pages:
        clean = read_gray(page)
        for light in LIGHT:
            for noise in NOISE:
                damaged = degrade(clean, light, noise, page.stem)
                for label, order, denoiser in all_settings():
                    result = run(damaged, order, denoiser)
                    rows.append({
                        "problem": f"{light} + {noise}", "image": page.name,
                        "denoiser": label, "order": " > ".join(order) or "-",
                        "psnr": psnr(clean, result), "ssim": ssim(clean, result),
                        "edge": edge_score(clean, result),
                    })
    return rows


def measure_single_problems():
    """Try the orders on pages that are clean or have only one problem."""
    rows = []
    for page in sorted(CLEAN.glob("*.png")):
        clean = read_gray(page)
        images = {"clean page": clean}
        for kind in ("gaussian", "saltpepper", "uneven", "blur", "lowcontrast"):
            images[kind] = read_gray(DEGRADED / f"{page.stem}_{kind}.png")
        for problem, image in images.items():
            settings = [("nothing", ())] + [(BEST_DENOISER, order) for order in ORDERS]
            for label, order in settings:
                if problem == "clean page" and not order:
                    continue  # identical images have an infinite PSNR
                result = run(image, order, label)
                rows.append({
                    "problem": problem, "image": page.name,
                    "denoiser": label, "order": " > ".join(order) or "-",
                    "psnr": psnr(clean, result), "ssim": ssim(clean, result),
                    "edge": edge_score(clean, result),
                })
    return rows


def draw_figure():
    """Show a small piece of one page with a shadow and noise, for three orders."""
    clean = read_gray(CLEAN / "clean_05.png")
    crop = np.s_[540:625, 298:538]
    figure, axes = plt.subplots(len(NOISE), 2 + len(FIGURE_ORDERS), figsize=(18, 3.9))
    for noise, line in zip(NOISE, axes):
        damaged = degrade(clean, "shadow", noise, "clean_05")
        panels = [("clean", clean), (f"shadow + {noise}", damaged)]
        panels += [(" > ".join(order), run(damaged, order, BEST_DENOISER))
                   for order in FIGURE_ORDERS]
        for (title, image), axis in zip(panels, line):
            axis.imshow(image[crop], cmap="gray", vmin=0, vmax=255)
            axis.set_title(title, fontsize=11)
            axis.axis("off")
    figure.tight_layout()
    figure.savefig(OUTPUT / "orders.png", dpi=110)
    plt.close(figure)


def draw_real_pages():
    figure, axes = plt.subplots(2, 4, figsize=(15, 10))
    for name, column in zip(("bad_01", "bad_04", "bad_14", "bad_18"), axes.T):
        image = read_gray(f"data/real/{name}.png")
        result = run(image, ("stretch", "denoise", "flatten"), BEST_DENOISER)
        for title, panel, axis in zip((name, "stretch > denoise > flatten"),
                                      (image, result), column):
            axis.imshow(panel, cmap="gray", vmin=0, vmax=255)
            axis.set_title(title)
            axis.axis("off")
    figure.tight_layout()
    figure.savefig(OUTPUT / "real_pages.png", dpi=110)
    plt.close(figure)


def summarise(rows):
    groups = {}
    for row in rows:
        key = row["problem"], row["denoiser"], row["order"]
        groups.setdefault(key, []).append((row["psnr"], row["ssim"], row["edge"]))
    return [
        dict(zip(
            ("problem", "denoiser", "order", "images", "psnr", "ssim", "edge"),
            (*key, len(scores), *(f"{v:.3f}" for v in np.mean(scores, axis=0))),
        ))
        for key, scores in groups.items()
    ]


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, results in [("two_problems", measure()), ("one_problem", measure_single_problems())]:
        summary = summarise(results)
        write_csv(OUTPUT / f"{name}_per_image.csv", results)
        write_csv(OUTPUT / f"{name}_summary.csv", summary)
        print(f"\n{name}")
        for row in summary:
            print(f"{row['problem']:<27}{row['denoiser']:<14}{row['order']:<32}"
                  f"{row['psnr']:>8}{row['ssim']:>7}{row['edge']:>7}")
    draw_figure()
    draw_real_pages()
