# Robust Image Enhancement and Restoration System

Semester project for Digital Image Processing, Computer Engineering,
An-Najah National University. Team: Ihab and Amr.

The goal is a pipeline that improves degraded images using classical methods
only, with no pretrained AI enhancement models.

The image domain is scanned documents: old exam papers.

**Status:** in development. The degradation script, intensity methods, spatial and
frequency filters and quality metrics work, and experiments 1 to 5 are done. The final
pipeline is `stretch`, `median`, `flatten`. The main command line applies all of these
methods.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Usage

```powershell
.venv\Scripts\python.exe make_degraded.py
.venv\Scripts\python.exe make_degraded.py --input data/test/clean --output data/test/degraded
.venv\Scripts\python.exe main.py path\to\image.jpg --steps stretch gamma --gamma 0.8
.venv\Scripts\python.exe main.py path\to\image.jpg --steps median gaussian --ksize 3 --sigma 1 --border reflect
.venv\Scripts\python.exe -m experiments.analysis
.venv\Scripts\python.exe -m experiments.exp1_intensity
.venv\Scripts\python.exe -m experiments.exp2_filters
.venv\Scripts\python.exe -m experiments.exp3_smoothing
.venv\Scripts\python.exe -m experiments.exp4_lighting
.venv\Scripts\python.exe -m experiments.exp4_order
.venv\Scripts\python.exe -m experiments.frequency_demo
.venv\Scripts\python.exe -m unittest
```

### Window version

`gui.py` opens a window that runs the same methods: open an image, choose and order the
steps, move the sliders, and compare before and after with their histograms. With a clean
version of the same page it also shows PSNR and SSIM. **Show spectrum** switches both
images to their centred magnitude spectra.

```powershell
.venv\Scripts\python.exe gui.py
```

To make it a single Windows program, `dist\ExamPageRestorer.exe`, which runs without
Python:

```powershell
.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name ExamPageRestorer gui.py
```

`make_degraded.py` makes five copies of each clean page: Gaussian noise,
salt-and-pepper noise, uneven illumination, blur and low contrast. The same seed
always gives the same result, and `pairs.csv` records the settings used.

`main.py` applies `gamma`, `stretch`, `equalize`, `mean`, `gaussian`, `median`,
`lowpass`, `highpass` and `flatten` (uneven lighting) in the order given by
`--steps`, and saves the image after every step in `outputs`. The spatial filters share one `--ksize` (odd, at least 3).
`--border` applies to mean and Gaussian; median always replicates the edge. The
frequency filters take `--cutoff`, `--shape` and `--order`.

## Final evaluation

The frozen pipeline and all its parameters are in `experiments/final_pipeline.json`.
With the test pages in `data/test` and their degraded copies created (see Usage):

```powershell
.venv\Scripts\python.exe -m experiments.exp5_final
```

Results are written to `outputs/exp5/`; see the experiment 5 entry in
`experiments/LOG.md`.

For privacy, the image outputs of experiment 5 (real-page panels, intermediate images
and failure crops) show exam content and are not committed. The command above
generates them locally. Only the result tables and the score sheet are committed.

On the four real test pages (no clean reference; scores from 1 to 3), mean paper
evenness rose from 1.25 to 2.50 and readability from 1.50 to 1.75; thin-stroke
preservation averaged 1.75. This visual assessment was AI-assisted and manually
reviewed by Amr.

To run the same pipeline on one image:

```powershell
.venv\Scripts\python.exe main.py path\to\image.jpg --steps stretch median flatten
```

## Dataset

At least 30 different pages, with 10 of them kept in `data/test` and never used
for tuning. The pages are not uploaded, because this repository is public and
they may be copyrighted or show personal details. `data/sources.csv` records
where each page came from.

## Folders

| Path | Contents |
|------|----------|
| `data/clean` | Clean reference images |
| `data/degraded` | Degraded copies generated from the clean images |
| `data/real` | Photos that are already degraded |
| `data/test` | The 10 held-out images (`clean`, `degraded`, `real`), used only for the final evaluation |
| `data/sources.csv` | Where each image came from, and its split |
| `dip/` | Image-processing code |
| `experiments/` | Experiment scripts and the experiment log |
| `outputs/` | Generated results (not committed by default) |
| `report/` | Technical report |
| `tests/` | Automated tests |

## Contributions

Each student commits under their own name. This section will hold the individual
contribution statement.

## AI assistance disclosure

This project is developed with help from Claude (Anthropic). Claude wrote the
initial project skeleton: the folder layout, image loading and saving, the
pipeline runner, the command line and their tests. It also wrote the degradation
functions and script (`dip/degrade.py`, `make_degraded.py`) and their tests. At
Ihab's request, Claude wrote the intensity methods and histogram equalization
(`dip/intensity.py`), the adjacency code (`dip/neighborhood.py`), their tests, the
page analysis and experiment 1 (`experiments/analysis.py`,
`experiments/exp1_intensity.py`), the frequency filters and their demonstration
(`dip/frequency.py`, `experiments/frequency_demo.py`), the lighting correction
(`dip/illumination.py`) and experiment 4 (`experiments/exp4_lighting.py`,
`experiments/exp4_order.py`), and drafted the
log entries for these. At
Amr's request, Claude also wrote the spatial filtering code (`dip/filters.py`:
NumPy convolution with border handling, mean and Gaussian filters, and an
OpenCV-based median filter), the quality metrics (`dip/metrics.py`: PSNR and SSIM
in NumPy) and their tests (`tests/test_filters.py`, `tests/test_metrics.py`).
Also at Amr's request, Claude connected the filters to the command line
(`main.py`, `tests/test_cli_filters.py`), wrote and ran experiment 2
(`experiments/exp2_filters.py`), and drafted its log entry and findings.
Also at Amr's request, Claude wrote and ran experiment 3
(`experiments/exp3_smoothing.py`, `tests/test_exp3.py`) and drafted its log entry
and findings. Also at Amr's request, Claude wrote the frozen pipeline file
(`experiments/final_pipeline.json`), wrote and ran experiment 5
(`experiments/exp5_final.py`, `tests/test_exp5.py`), and drafted its log entries,
scoring rubric and failure analysis. The visual assessment of the real test pages was
AI-assisted and manually reviewed by Amr; Claude entered the reviewed scores,
calculated the averages and summarised them. At Ihab's request, Claude
also wrote the window version (`gui.py`, `tests/test_gui.py`). AI
help is recorded in this section, not in individual commit messages. Update it as the
work goes on.
