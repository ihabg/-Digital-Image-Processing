# Experiment log

Add one entry per run, newest first. Only record results that were really measured.

| Date | Who | Experiment (1-5) | Images | Parameters | Result | Conclusion |
|------|-----|------------------|--------|------------|--------|------------|
| 2026-12-18 | Ihab | 1 | 15 development pages, low-contrast and uneven copies; visual check on bad_01, bad_18 and clean_05 | Gamma 0.5, 1.5, 2.5; stretch 1-99%; equalization | See below | Stretching for low contrast; no global method fixes uneven lighting |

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
