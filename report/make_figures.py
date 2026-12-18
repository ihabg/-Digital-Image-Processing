"""Make the figures that are only used in the report, in outputs/report.

The last two figures show the held-out pages with the frozen pipeline and are only for
presenting experiment 5. Run from the project folder, after make_degraded.py (also for
data/test):
    python report/make_figures.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dip.filters import gaussian_filter, mean_filter, median_filter
from dip.frequency import high_pass, low_pass
from dip.illumination import correct_illumination, estimate_background
from dip.intensity import contrast_stretch, equalize_histogram, gamma_correction
from dip.io_utils import read_gray
from dip.pipeline import run_pipeline
from experiments.exp5_final import load_pipeline, worst_region

OUTPUT = Path("outputs/report")
CLEAN = "data/clean/clean_05.png"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8})


def degraded(kind):
    return read_gray(f"data/degraded/clean_05_{kind}.png")


def draw(name, rows, height):
    """Draw rows of (title, image) panels at the width of the report text."""
    figure, axes = plt.subplots(len(rows), len(rows[0]), figsize=(6.5, height), squeeze=False)
    for row, line in zip(rows, axes):
        for (title, image), axis in zip(row, line):
            axis.imshow(image, cmap="gray", vmin=0, vmax=255)
            axis.set_title(title, pad=3)
            axis.set_xticks([])
            axis.set_yticks([])
            for side in axis.spines.values():
                side.set_color("#bbbbbb")
    figure.tight_layout(pad=0.3, h_pad=0.7, w_pad=0.5)
    figure.savefig(OUTPUT / name, dpi=250, bbox_inches="tight", pad_inches=0.02)
    plt.close(figure)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    clean = read_gray(CLEAN)

    names = [("Clean", None), ("Gaussian noise", "gaussian"), ("Salt-and-pepper", "saltpepper"),
             ("Uneven lighting", "uneven"), ("Blur", "blur"), ("Low contrast", "lowcontrast")]
    pages = [(title, degraded(kind) if kind else clean) for title, kind in names]
    crop = np.s_[180:300, 50:210]
    draw("degradations.png", [pages, [("detail", page[crop]) for _, page in pages]], 2.6)

    methods = [("no change", lambda image: image), ("gamma 0.5", lambda image: gamma_correction(image, 0.5)),
               ("stretch 1-99%", contrast_stretch), ("equalization", equalize_histogram)]
    inputs = [("Low contrast", degraded("lowcontrast")), ("Uneven", degraded("uneven"))]
    draw("intensity.png", [[(f"{label}:\n{name}", method(image)) for label, image in inputs
                            for name, method in methods]], 1.75)

    crop = np.s_[540:625, 60:270]
    rows = []
    for title, kind in (("Gaussian noise", "gaussian"), ("Salt-and-pepper", "saltpepper")):
        image = degraded(kind)
        rows.append([(title, image[crop]), ("mean 3×3", mean_filter(image, 3)[crop]),
                     ("Gaussian 3×3", gaussian_filter(image, 3)[crop]),
                     ("median 3×3", median_filter(image, 3)[crop]),
                     ("median 7×7", median_filter(image, 7)[crop])])
    draw("spatial.png", rows, 1.55)

    crop = np.s_[180:290, 50:260]
    draw("cutoffs.png", [
        [(f"{shape} low-pass, 0.1", low_pass(clean, 0.1, shape.lower())[crop])
         for shape in ("Ideal", "Gaussian", "Butterworth")],
        [("Gaussian low-pass, 0.05", low_pass(clean, 0.05)[crop]),
         ("Gaussian low-pass, 0.2", low_pass(clean, 0.2)[crop]),
         ("Gaussian high-pass, 0.1", high_pass(clean, 0.1)[crop])],
    ], 2.75)

    row = []
    for title, image in (("synthetic shadow", degraded("uneven")), ("real page bad_04", read_gray("data/real/bad_04.png"))):
        background = np.clip(estimate_background(image), 0, 255)
        row += [(title, image), ("background", background), ("corrected", correct_illumination(image))]
    draw("lighting.png", [row], 1.7)

    steps = load_pipeline()

    def final(image):
        return run_pipeline(image, steps)[-1][1]

    rows = []
    for name, kind, title, label in (("clean_25", "uneven", "uneven lighting", "success"),
                                     ("clean_27", "gaussian", "Gaussian noise", "failure")):
        clean = read_gray(f"data/test/clean/{name}.png")
        damaged = read_gray(f"data/test/degraded/{name}_{kind}.png")
        result = final(damaged)
        # The failure shows the window that lost most; the success, writing in the shadow.
        crop = np.s_[505:625, 370:610] if label == "success" else worst_region(clean, damaged, result)
        rows.append([("clean", clean[crop]), (title, damaged[crop]), (f"output: {label}", result[crop])])
    draw("test_pages.png", rows, 2.6)

    row = []
    for name in ("bad_07", "bad_08", "bad_09", "bad_10"):
        image = read_gray(f"data/test/real/{name}.png")
        row += [(name, image), ("after", final(image))]
    draw("test_real.png", [row], 1.6)
