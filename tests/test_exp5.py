import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dip import frequency
from dip.io_utils import read_gray, write_image
from dip.pipeline import run_pipeline
from experiments.exp5_final import (
    PIPELINE_FILE,
    load_pipeline,
    worst_region,
    write_rubric,
)
from main import main

# These tests use synthetic images only and never read data/test.


class FinalPipelineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_frozen_settings(self):
        steps = json.loads(PIPELINE_FILE.read_text(encoding="utf-8"))["steps"]
        self.assertEqual(
            [(s["name"], s["params"]) for s in steps],
            [("stretch", {"low_percent": 1, "high_percent": 99}),
             ("median", {"size": 3}),
             ("flatten", {"window": 25, "cutoff": 0.01})],
        )
        self.assertEqual(frequency.PADDING, 64)

    def test_matches_the_command_line(self):
        image = np.random.default_rng(0).integers(40, 220, (60, 70), dtype=np.uint8)
        source = self.folder / "page.png"
        write_image(source, image)
        with contextlib.redirect_stdout(io.StringIO()):
            main([str(source), "--output", str(self.folder / "out"),
                  "--steps", "stretch", "median", "flatten"])
        np.testing.assert_array_equal(
            read_gray(self.folder / "out" / "page" / "03_flatten.png"),
            run_pipeline(image, load_pipeline())[-1][1],
        )

    def test_missing_parameter_is_rejected(self):
        settings = json.loads(PIPELINE_FILE.read_text(encoding="utf-8"))
        del settings["steps"][2]["params"]["cutoff"]
        path = self.folder / "incomplete.json"
        path.write_text(json.dumps(settings), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_pipeline(path)

    def test_worst_region_finds_the_damage(self):
        clean = np.full((100, 120), 200, dtype=np.uint8)
        after = clean.copy()
        after[70:80, 90:100] = 0
        rows, columns = worst_region(clean, clean, after, size=(10, 10))
        self.assertEqual((rows.start, columns.start), (70, 90))

    def test_filled_rubric_is_not_overwritten(self):
        path = self.folder / "rubric.csv"
        path.write_text("my scores", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            write_rubric(path, ["a.png"])
        self.assertEqual(path.read_text(encoding="utf-8"), "my scores")


if __name__ == "__main__":
    unittest.main()
