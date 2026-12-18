"""Create degraded copies of every clean image.

Development images:  python make_degraded.py
Held-out images:     python make_degraded.py --input data/test/clean --output data/test/degraded
"""

import argparse
import csv
import zlib
from pathlib import Path

import numpy as np

from dip import degrade
from dip.io_utils import read_gray, write_image

EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def make_rng(seed, name):
    """Give each output its own repeatable noise, whatever else is in the folder."""
    return np.random.default_rng([seed, zlib.crc32(name.encode("utf-8"))])


def fraction(text):
    value = float(text)
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return value


def positive(text):
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create degraded copies of clean images")
    parser.add_argument("--input", default="data/clean")
    parser.add_argument("--output", default="data/degraded")
    parser.add_argument("--seed", type=int, default=0, help="same seed, same noise")
    parser.add_argument("--noise-sigma", type=positive, default=20)
    parser.add_argument("--salt-pepper", type=fraction, default=0.05)
    parser.add_argument("--shadow", type=fraction, default=0.7)
    parser.add_argument("--blur-sigma", type=positive, default=1.5)
    parser.add_argument("--contrast-low", type=int, default=100)
    parser.add_argument("--contrast-high", type=int, default=170)
    args = parser.parse_args(argv)
    if args.seed < 0:
        parser.error("--seed cannot be negative")
    if not 0 <= args.contrast_low < args.contrast_high <= 255:
        parser.error("contrast limits must satisfy 0 <= low < high <= 255")

    source = Path(args.input)
    if not source.is_dir():
        parser.error(f"Folder not found: {source}")
    paths = sorted(p for p in source.iterdir() if p.suffix.lower() in EXTENSIONS)
    if not paths:
        parser.error(f"No images in {source}")
    if len({p.stem.lower() for p in paths}) < len(paths):
        parser.error("Two images share a name; rename one of them")

    kinds = {
        "gaussian": (
            f"sigma={args.noise_sigma}",
            lambda image, rng: degrade.gaussian_noise(image, args.noise_sigma, rng),
        ),
        "saltpepper": (
            f"amount={args.salt_pepper}",
            lambda image, rng: degrade.salt_pepper_noise(image, args.salt_pepper, rng),
        ),
        "uneven": (
            f"strength={args.shadow}",
            lambda image, rng: degrade.uneven_illumination(image, args.shadow),
        ),
        "blur": (
            f"sigma={args.blur_sigma}",
            lambda image, rng: degrade.blur(image, args.blur_sigma),
        ),
        "lowcontrast": (
            f"low={args.contrast_low} high={args.contrast_high}",
            lambda image, rng: degrade.low_contrast(
                image, args.contrast_low, args.contrast_high
            ),
        ),
    }

    output = Path(args.output)
    rows = []
    for path in paths:
        image = read_gray(path)
        for kind, (parameters, function) in kinds.items():
            name = f"{path.stem}_{kind}.png"
            write_image(output / name, function(image, make_rng(args.seed, name)))
            rows.append([name, path.name, kind, parameters, args.seed])

    with open(output / "pairs.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["degraded", "clean", "type", "parameters", "seed"])
        writer.writerows(rows)
    print(f"Created {len(rows)} degraded images from {len(paths)} clean images in {output}")


if __name__ == "__main__":
    main()
