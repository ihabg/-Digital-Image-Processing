# Experiment log

Add one entry per run, newest first. Only record results that were really measured.

| Date | Who | Experiment (1-5) | Images | Parameters | Result | Conclusion |
|------|-----|------------------|--------|------------|--------|------------|
| 2026-12-18 | Ihab | 4, part 1 | 15 development pages, uneven copies; visual check on bad_01, bad_04, bad_11 and bad_18 | Divide by background: window 1-41, cutoff 0.005-0.02 | See below | Window 25, cutoff 0.01 removes shadows that gamma and stretching leave |
| 2026-12-18 | Amr | 2 | 15 development pages, Gaussian and salt-and-pepper copies | Mean, median, Gaussian at 3, 5, 7 | See below | Median 3x3 for salt-and-pepper; Gaussian 3x3 keeps edges best under Gaussian noise |
| 2026-12-18 | Ihab | 1 | 15 development pages, low-contrast and uneven copies; visual check on bad_01, bad_18 and clean_05 | Gamma 0.5, 1.5, 2.5; stretch 1-99%; equalization | See below | Stretching for low contrast; no global method fixes uneven lighting |

## Experiment 4, part 1: correcting uneven lighting (2026-12-18, Ihab)

Experiment 1 showed that one mapping for the whole page cannot remove a shadow. Here
the page is divided by an estimate of its background (`dip/illumination.py`): a
morphological closing removes the ink, then a strong Gaussian low-pass keeps only the
lighting. Reproduce with `python -m experiments.exp4_lighting`.

| Method on the uneven pages | PSNR mean (dB) | PSNR worst page | SSIM mean |
|---|---|---|---|
| No change | 8.76 | 8.56 | 0.866 |
| Gamma 0.5 | 13.59 | 13.31 | 0.917 |
| Stretch 1-99% | 8.16 | 5.43 | 0.846 |
| Divide, no closing, cutoff 0.01 | 30.93 | 24.68 | 0.987 |
| Divide, window 9, cutoff 0.01 | 42.26 | 32.71 | 0.997 |
| Divide, window 25, cutoff 0.005 | 40.69 | 35.77 | 0.997 |
| **Divide, window 25, cutoff 0.01** | **44.03** | 35.06 | 0.997 |
| Divide, window 25, cutoff 0.02 | 43.84 | 32.90 | 0.997 |
| Divide, window 41, cutoff 0.01 | 43.95 | 36.59 | 0.998 |

- **The correction must vary across the page.** Dividing by the background gains about
  30 dB over gamma 0.5.
- **The closing matters.** Without it, text darkens the estimated background and comes
  out too pale (30.93 dB).
- **Window and cutoff:** the window must be wider than the pen strokes. Results change
  little between 25 and 41, so the choice is not sensitive.
- **Real pages (visual check only):** the grey background and soft shadows almost
  disappear. The black band on bad_01 stays, blurred writing stays blurred, and dark
  objects beside the paper (bad_04, bad_11) leave marks.
- **Limits:** our synthetic shadow is smooth and is made by multiplication, which a
  division reverses almost exactly, so real shadows will improve less. The darkest
  corner of a page stays slightly grey. Noisy pages have not been tested yet; that is
  the next part of experiment 4.

## Experiment 2: mean, median and Gaussian filtering (2026-12-18, Amr)

**Setup.** The 15 clean development pages in `data/clean` and their Gaussian-noise
(sigma 20) and salt-and-pepper (5%) copies; `data/test` was not used. Each filter at
3x3, 5x5 and 7x7, with reflect borders for mean and Gaussian (median replicates) and
Gaussian sigma derived from the size (0.8, 1.1, 1.4). PSNR, SSIM and the edge score
(correlation of Sobel gradient magnitudes) are against the clean page, averaged over
the pages. Time is the average over pages of the median of 3 runs, on one computer.
Reproduce with `python -m experiments.exp2_filters`; results are in `outputs/exp2/`.

| Noise | Filter | Size | PSNR (dB) | SSIM | Edge | Time (ms) |
|---|---|---|---|---|---|---|
| gaussian | no filter | - | 24.61 | 0.498 | 0.966 | - |
| gaussian | mean | 3 | 21.49 | 0.787 | 0.848 | 33.3 |
| gaussian | mean | 5 | 19.30 | 0.763 | 0.549 | 74.5 |
| gaussian | mean | 7 | 18.66 | 0.736 | 0.438 | 130.7 |
| gaussian | median | 3 | 22.72 | 0.745 | 0.869 | 0.2 |
| gaussian | median | 5 | 19.76 | 0.736 | 0.720 | 1.1 |
| gaussian | median | 7 | 19.03 | 0.730 | 0.622 | 20.8 |
| gaussian | gaussian | 3 | 23.41 | 0.792 | 0.931 | 31.5 |
| gaussian | gaussian | 5 | 21.44 | 0.822 | 0.841 | 69.8 |
| gaussian | gaussian | 7 | 20.43 | 0.814 | 0.761 | 134.6 |
| saltpepper | no filter | - | 16.26 | 0.395 | 0.661 | - |
| saltpepper | mean | 3 | 20.31 | 0.522 | 0.692 | 30.0 |
| saltpepper | mean | 5 | 19.06 | 0.584 | 0.480 | 72.3 |
| saltpepper | mean | 7 | 18.58 | 0.638 | 0.393 | 130.3 |
| saltpepper | median | 3 | 23.07 | 0.917 | 0.888 | 0.2 |
| saltpepper | median | 5 | 19.48 | 0.798 | 0.741 | 1.0 |
| saltpepper | median | 7 | 18.57 | 0.755 | 0.631 | 19.3 |
| saltpepper | gaussian | 3 | 21.19 | 0.531 | 0.729 | 30.9 |
| saltpepper | gaussian | 5 | 20.67 | 0.586 | 0.710 | 73.9 |
| saltpepper | gaussian | 7 | 20.07 | 0.636 | 0.674 | 142.3 |

**Findings**

1. **Salt-and-pepper: median 3x3 is clearly best.** 23.07 dB, SSIM 0.917 and edge
   0.888, against 16.26 / 0.395 / 0.661 unfiltered. It had the best SSIM and edge
   score on all 15 pages. Mean and Gaussian spread each extreme pixel into grey spots.
2. **Gaussian noise: Gaussian filtering keeps edges best.** Gaussian 3x3 had the best
   edge score on all 15 pages (0.931). Gaussian 5x5 had the best mean SSIM (0.822).
3. **Smoothing can make a page worse.** For Gaussian noise every setting lowered the
   mean edge score, and also the mean PSNR (24.61 dB unfiltered, 23.41 dB at best).
   SSIM rose on all 15 pages (0.498 to 0.79-0.82). The likely reason: paper gets
   smoother, which SSIM rewards, while thin dark strokes turn grey, which costs PSNR.
4. **Larger windows trade detail for smoothness.** Edge score falls with size for
   every filter and both noise types, most for the mean filter (0.848 to 0.438 on
   Gaussian noise). In the figures, median 5x5 and 7x7 erase table lines and break
   letters, and even 3x3 damages some thin lines.
5. **Run time.** OpenCV's median (0.2-21 ms) is far faster than our NumPy mean and
   Gaussian (30-142 ms), whose time grows with the number of kernel weights. This
   compares implementations, not only filter types.

## Experiment 1: intensity methods versus histogram equalization

Average over 15 pages, compared with the clean page. "Worse" counts the pages whose
PSNR / SSIM fell below leaving the degraded page unchanged.

| Method | Low contrast: PSNR (dB) | SSIM | Worse | Uneven: PSNR (dB) | SSIM | Worse |
|---|---|---|---|---|---|---|
| No change | 10.00 | 0.791 | - | 8.76 | 0.866 | - |
| Gamma 0.5 | 14.28 | 0.788 | 0 / 10 | 13.59 | 0.917 | 0 / 0 |
| Gamma 1.5 | 7.29 | 0.738 | 15 / 15 | 6.30 | 0.759 | 15 / 15 |
| Gamma 2.5 | 4.31 | 0.559 | 15 / 15 | 3.85 | 0.547 | 15 / 15 |
| Stretch 1-99% | 30.59 | 0.980 | 0 / 0 | 8.16 | 0.846 | 10 / 7 |
| Equalization | 9.57 | 0.520 | 11 / 13 | 5.77 | 0.710 | 15 / 15 |

- **Low contrast:** stretching wins clearly. Our low-contrast copies were made with a
  linear squeeze, which a linear stretch almost reverses, so real faded pages may
  improve less.
- **Uneven lighting:** gamma 0.5 scores best because it brightens the whole page, but
  the shadow is still visible. One mapping for the whole image cannot treat the same
  grey as paper in one corner and as ink in another.
- **When enhancement makes a page worse:** equalization spreads grey levels according
  to how common they are. Most of a page is paper, so it exaggerates small
  differences in the paper, thickens the text and deepens shadows. It also damages
  clean_05, which needed no correction.
- **Real pages (visual check only, no reference):** stretching makes bad_01 easier to
  read; equalization darkens its edges and the shadow in bad_18.

## Frequency filtering: effect of the cutoff, and ringing

Date: 2026-12-18. Who: Ihab. Script: `experiments/frequency_demo.py`. This prepares
experiment 3, which compares spatial and frequency-domain smoothing.

Variance (variation around the mean) of clean_05 kept by a low-pass filter:

| Cutoff (cycles per pixel) | Ideal | Gaussian | Butterworth, order 2 |
|---|---|---|---|
| 0.05 | 26.6% | 22.7% | 21.5% |
| 0.1 | 43.1% | 36.9% | 37.0% |
| 0.2 | 59.5% | 55.0% | 54.3% |

Overshoot beside a sharp 0-200 edge at cutoff 0.1: ideal 8.8%, Butterworth 3.4%,
Gaussian 0.0%.

- **Cutoff:** a lower low-pass cutoff removes more detail. On clean_05 the small text
  is hard to read at 0.05 with every shape, and readable at 0.2. A higher high-pass
  cutoff keeps only finer edges.
- **Ringing:** the ideal filter stops suddenly at the cutoff, so ripples appear around
  text. The Gaussian filter falls smoothly and shows none. Butterworth is in between.
- **Spectra:** Gaussian and salt-and-pepper noise raise all frequencies, including the
  outer ones. Blur removes the outer frequencies. Uneven lighting changes mainly the
  centre, because it varies slowly across the page.
