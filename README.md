# Robust Image Enhancement and Restoration System

Semester project for Digital Image Processing, Computer Engineering,
An-Najah National University. Team: Ihab and Amr.

The goal is a pipeline that improves degraded images using classical methods
only, with no pretrained AI enhancement models.

**Status:** early development. Convolution and the mean, Gaussian and median
filters are in `dip/filters.py`, but the command line does not apply them yet:
it loads an image and saves it as grayscale. The image domain (scanned
documents, low-light scenes or industrial inspection) is not chosen.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Usage

```powershell
.venv\Scripts\python.exe main.py path\to\image.jpg --output outputs
.venv\Scripts\python.exe -m unittest
```

## Folders

| Path | Contents |
|------|----------|
| `data/clean` | Clean reference images |
| `data/degraded` | Degraded copies generated from the clean images |
| `data/real` | Photos that are already degraded |
| `data/test` | The 10 held-out images, used only for the final evaluation |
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
pipeline runner, the command line and their tests. At Amr's request, Claude also
wrote the spatial filtering code (`dip/filters.py`: NumPy convolution with border
handling, mean and Gaussian filters, and an OpenCV-based median filter), the
quality metrics (`dip/metrics.py`: PSNR and SSIM in NumPy) and their tests
(`tests/test_filters.py`, `tests/test_metrics.py`). AI help is recorded in this
section, not in individual commit messages. Update it as the work goes on.