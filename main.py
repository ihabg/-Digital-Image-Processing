"""Command-line entry point: python main.py photo.jpg --output outputs"""

import argparse
from pathlib import Path

from dip.io_utils import read_gray, write_image
from dip.pipeline import run_pipeline


def build_steps(args):
    """Return the (name, function) steps to run, in order.

    Empty for now: each enhancement method is added here with its parameters.
    """
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description="Classical image enhancement pipeline")
    parser.add_argument("input", help="image to process")
    parser.add_argument("--output", default="outputs", help="folder for the results")
    args = parser.parse_args(argv)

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
