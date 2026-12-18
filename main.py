"""Command-line entry point.

Example: python main.py photo.jpg --steps stretch gamma --gamma 0.8
"""

import argparse
from pathlib import Path

from dip.filters import gaussian_filter, mean_filter, median_filter
from dip.frequency import SHAPES, high_pass, low_pass
from dip.illumination import correct_illumination
from dip.intensity import contrast_stretch, equalize_histogram, gamma_correction
from dip.io_utils import read_gray, write_image
from dip.pipeline import run_pipeline


# Each method takes the image and the command-line arguments. To add one, put it
# here and add its parameters in main().
METHODS = {
    "gamma": lambda image, args: gamma_correction(image, args.gamma),
    "stretch": lambda image, args: contrast_stretch(
        image, args.low_percent, args.high_percent
    ),
    "equalize": lambda image, args: equalize_histogram(image),
    "flatten": lambda image, args: correct_illumination(image, args.window),
    "mean": lambda image, args: mean_filter(image, args.ksize, args.border),
    "gaussian": lambda image, args: gaussian_filter(
        image, args.ksize, args.sigma, args.border
    ),
    "median": lambda image, args: median_filter(image, args.ksize),
    "lowpass": lambda image, args: low_pass(image, args.cutoff, args.shape, args.order),
    "highpass": lambda image, args: high_pass(image, args.cutoff, args.shape, args.order),
}


def build_steps(args):
    """Return the (name, function) steps to run, in the order given by --steps."""
    return [
        (name, lambda image, method=METHODS[name]: method(image, args))
        for name in args.steps
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Classical image enhancement pipeline")
    parser.add_argument("input", help="image to process")
    parser.add_argument("--output", default="outputs", help="folder for the results")
    parser.add_argument("--steps", nargs="+", choices=METHODS, default=[],
                        help="methods to apply, in order")
    parser.add_argument("--gamma", type=float, default=0.5,
                        help="below 1 brightens, above 1 darkens")
    parser.add_argument("--low-percent", type=float, default=1,
                        help="stretch: percentile that becomes black")
    parser.add_argument("--high-percent", type=float, default=99,
                        help="stretch: percentile that becomes white")
    parser.add_argument("--window", type=int, default=25,
                        help="flatten: odd size, wider than the thickest pen stroke")
    parser.add_argument("--ksize", type=int, default=3,
                        help="mean, gaussian, median: odd window size, at least 3")
    parser.add_argument("--sigma", type=float,
                        help="gaussian: standard deviation; derived from --ksize if omitted")
    parser.add_argument("--border", choices=["reflect", "replicate", "constant"],
                        default="reflect",
                        help="mean, gaussian: how pixels beyond the edge are filled "
                             "(median always replicates)")
    parser.add_argument("--cutoff", type=float, default=0.2,
                        help="lowpass/highpass: cycles per pixel, up to 0.5")
    parser.add_argument("--shape", choices=SHAPES, default="gaussian",
                        help="lowpass/highpass: filter shape")
    parser.add_argument("--order", type=int, default=2,
                        help="lowpass/highpass: butterworth steepness")
    args = parser.parse_args(argv)
    if args.window < 1 or args.window % 2 == 0:
        parser.error("--window must be a positive odd number")
    if args.ksize < 3 or args.ksize % 2 == 0:
        parser.error("--ksize must be an odd number, at least 3")
    if args.sigma is not None and not args.sigma > 0:
        parser.error("--sigma must be greater than 0")
    if not args.gamma > 0:
        parser.error("--gamma must be greater than 0")
    if not 0 <= args.low_percent < args.high_percent <= 100:
        parser.error("percentiles must satisfy 0 <= low < high <= 100")
    if not 0 < args.cutoff <= 0.5:
        parser.error("--cutoff must be above 0 and at most 0.5")
    if args.order < 1:
        parser.error("--order must be at least 1")

    try:
        image = read_gray(args.input)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))

    folder = Path(args.output) / Path(args.input).stem
    for index, (name, result) in enumerate(run_pipeline(image, build_steps(args))):
        path = folder / f"{index:02d}_{name}.png"
        write_image(path, result)
        print(f"Saved {path}")


if __name__ == "__main__":
    main()
