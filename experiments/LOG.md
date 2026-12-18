# Experiment log

Add one entry per run, newest first. Only record results that were really measured.

| Date | Who | Experiment (1-5) | Images | Parameters | Result | Conclusion |
|------|-----|------------------|--------|------------|--------|------------|
| 2026-12-18 | Amr | 5 | 30 degraded test images, 4 real test pages | Frozen pipeline | See below | Large gains on lighting, contrast and salt-and-pepper; loses PSNR on Gaussian noise and blur; real pages get evener paper but little readability gain |
| 2026-12-18 | Amr | 5, freeze | None evaluated | Stretch 1-99%, median 3x3, flatten window 25, cutoff 0.01 | Pipeline frozen before test evaluation | No setting changes after this entry |
| 2026-12-18 | Ihab | 4, part 2 | 15 development pages with two problems, then clean pages and pages with one problem; visual check on bad_01, bad_04, bad_14 and bad_18 | All 6 orders of denoise, flatten and stretch; median 3, Gaussian 3 and 5 | See below | Proposed pipeline: stretch, median 3x3, flatten. Denoise before flattening |
| 2026-12-18 | Amr | 3 | 15 development pages, Gaussian and salt-and-pepper copies | Ideal, Gaussian, Butterworth and spatial Gaussian, mean at cutoffs 0.05-0.3 | See below | Gaussian shape avoids ringing; low cutoffs destroy text |
| 2026-12-18 | Ihab | 4, part 1 | 15 development pages, uneven copies; visual check on bad_01, bad_04, bad_11 and bad_18 | Divide by background: window 1-41, cutoff 0.005-0.02 | See below | Window 25, cutoff 0.01 removes shadows that gamma and stretching leave |
| 2026-12-18 | Amr | 2 | 15 development pages, Gaussian and salt-and-pepper copies | Mean, median, Gaussian at 3, 5, 7 | See below | Median 3x3 for salt-and-pepper; Gaussian 3x3 keeps edges best under Gaussian noise |
| 2026-12-18 | Ihab | 1 | 15 development pages, low-contrast and uneven copies; visual check on bad_01, bad_18 and clean_05 | Gamma 0.5, 1.5, 2.5; stretch 1-99%; equalization | See below | Stretching for low contrast; no global method fixes uneven lighting |

## Experiment 5: final evaluation on the held-out pages (2026-12-18, Amr)

**Setup.** The pipeline frozen in commit `bec8cc5`, loaded from
`experiments/final_pipeline.json`, with no changes. Degraded set: the 30 images in
`data/test/degraded` (6 pages x 5 damage types, made with the default settings of
`make_degraded.py`), each scored against its clean page before and after. Time is the
whole pipeline without file reading or writing, median of 5 runs, on one computer.
Reproduce with `python -m experiments.exp5_final`; results go to `outputs/exp5/`.
For privacy, the image outputs (real-page panels, intermediate images and failure
crops) are generated locally and not committed, because they show exam content. Only
the result tables and the score sheet are committed.

Mean ± standard deviation:

| Damage | Images | PSNR before | PSNR after | PSNR change | SSIM before | SSIM after | SSIM change | Worse (PSNR / SSIM) | Time (ms) |
|---|---|---|---|---|---|---|---|---|---|
| gaussian | 6 | 24.53 ± 0.18 | 22.34 ± 1.5 | -2.18 ± 1.37 | 0.529 ± 0.053 | 0.75 ± 0.04 | 0.22 ± 0.052 | 5 / 0 | 270.57 ± 71.04 |
| saltpepper | 6 | 16.26 ± 0.06 | 22.23 ± 1.68 | 5.97 ± 1.73 | 0.423 ± 0.048 | 0.919 ± 0.026 | 0.496 ± 0.064 | 0 / 0 | 234.73 ± 49.8 |
| uneven | 6 | 8.82 ± 0.12 | 22.82 ± 1.77 | 13.99 ± 1.87 | 0.862 ± 0.007 | 0.926 ± 0.024 | 0.064 ± 0.019 | 0 / 0 | 243.14 ± 50.03 |
| blur | 6 | 19.97 ± 1.9 | 18.62 ± 2.59 | -1.35 ± 0.82 | 0.828 ± 0.042 | 0.827 ± 0.041 | -0.001 ± 0.005 | 6 / 3 | 253.8 ± 79.91 |
| lowcontrast | 6 | 10.04 ± 0.19 | 22.87 ± 1.83 | 12.83 ± 1.98 | 0.769 ± 0.032 | 0.926 ± 0.026 | 0.158 ± 0.029 | 0 / 0 | 241.24 ± 47.37 |
| all | 30 | 15.93 ± 5.99 | 21.78 ± 2.49 | 5.85 ± 6.99 | 0.682 ± 0.179 | 0.87 ± 0.078 | 0.187 ± 0.177 | 11 / 3 | 248.7 ± 62.36 |

**Main findings**

1. **Large gains on lighting and contrast damage.** Uneven lighting gains 13.99 dB
   and low contrast 12.83 dB on average, with higher SSIM.
2. **Salt-and-pepper improves well:** +5.97 dB, SSIM 0.423 to 0.919.
3. **Gaussian noise: PSNR and SSIM disagree.** PSNR falls on 5 of 6 pages (mean
   -2.18 dB) while SSIM rises on all 6 (0.529 to 0.750).
4. **Blur gets worse.** PSNR falls on all 6 pages (mean -1.35 dB); SSIM is unchanged
   on average. No step in the pipeline sharpens.
5. **The overall mean (+5.85 dB) hides this.** 11 of 30 images lost PSNR, and the
   spread of the change (6.99 dB) is larger than its mean.

**Failures: the three largest PSNR drops** (crops in `outputs/exp5/failures/`, placed
automatically where the squared error grew most)

| Image | Input | After stretch | After median | Output | Clean page through the pipeline |
|---|---|---|---|---|---|
| clean_27 Gaussian | 24.55 | 24.22 | 21.21 | 21.21 | 21.74 |
| clean_28 Gaussian | 24.44 | 23.00 | 21.29 | 21.29 | 21.82 |
| clean_30 Gaussian | 24.21 | 22.84 | 21.22 | 21.15 | 21.21 |

All three fail for the same reason: small, dense print. The 3x3 median removes parts
of thin strokes and merges letters, and the edge score falls from 0.97-0.99 to
0.88-0.91. The clean versions of these pages also drop to 21.2-21.8 dB, so the damage
comes from the filter, not mainly from leftover noise. Stretching first costs a
further 0.3-1.4 dB. Development used Gaussian noise of sigma 10 to choose the order;
this test set uses sigma 20.

**Real pages (no clean reference, so no PSNR or SSIM).** Before and after panels are
in `outputs/exp5/real/`; scores and notes are in `outputs/exp5/real_rubric.csv`. This
visual assessment was AI-assisted and manually reviewed by Amr.

| Score | Text readability | Even paper | Thin-stroke preservation (after only) |
|---|---|---|---|
| 1 | Several words cannot be read | Strong shadows or grey areas | Many thin lines or letter parts broken or lost |
| 2 | Readable with effort, or a few words lost | Mild unevenness or patches | Some breaks |
| 3 | All text reads comfortably | Paper looks uniformly white | Strokes as complete as in the input |

| Page | Readability before → after | Even paper before → after | Thin strokes after |
|---|---|---|---|
| bad_07 | 1 → 1 | 1 → 3 | 2 |
| bad_08 | 2 → 2 | 1 → 2 | 2 |
| bad_09 | 1 → 1 | 1 → 2 | 1 |
| bad_10 | 2 → 3 | 2 → 3 | 2 |
| **Mean** | **1.50 → 1.75** | **1.25 → 2.50** | **1.75** |

On these four pages the clearest gain is the paper: mean evenness rises from 1.25 to
2.50 and improves on every page. Readability barely changes (1.50 to 1.75), with only
bad_10 improving. Thin strokes average 1.75: some detail is lost on every page, most on
the handwriting in bad_09.

**Limitations.** Six clean and four real test pages from one source; synthetic damage
at one strength per type, one problem per image; the synthetic shadow and contrast
loss are smooth and easier to reverse than real ones. The visual scores are subjective,
AI-assisted, reviewed by one person who knew which panel was the output, and cover
only four pages.

## Pipeline frozen before test evaluation (2026-12-18, Amr)

The agreed final pipeline is the one proposed in experiment 4, part 2, chosen on
development pages only:

1. Contrast stretch, 1st to 99th percentile.
2. Median filter, 3x3 (replicated borders).
3. Flatten: background from a 25x25 closing and a Gaussian low-pass at cutoff 0.01
   cycles per pixel, then divide.

All parameters, including the ones fixed in the code, are in
`experiments/final_pipeline.json`. No page in `data/test` had been processed or scored
when these settings were fixed, and they will not be changed after seeing test results.

## Experiment 4, part 2: processing order (2026-12-18, Ihab)

**Setup.** Each clean development page gets a lighting problem (shadow 0.7, or contrast
100-170) and then noise (Gaussian sigma 10, or salt-and-pepper 5%). The same three steps
run in all six orders: denoise, flatten (window 25, cutoff 0.01) and stretch (1-99%).
Reproduce with `python -m experiments.exp4_order`; results go to `outputs/exp4_order/`.

Mean PSNR (dB) with the median 3x3 as the denoiser:

| Order | Shadow + Gaussian | Shadow + salt-pepper | Low contrast + Gaussian | Low contrast + salt-pepper | Mean PSNR | Mean SSIM |
|---|---|---|---|---|---|---|
| No processing | 8.71 | 8.23 | 9.93 | 9.25 | 9.03 | 0.348 |
| Denoise > flatten > stretch | 17.66 | 20.96 | 13.10 | 20.76 | 18.12 | 0.670 |
| Denoise > stretch > flatten | 17.31 | 20.91 | 13.69 | **20.99** | 18.23 | 0.677 |
| Flatten > denoise > stretch | 14.92 | 7.01 | 12.91 | 20.93 | 13.94 | 0.627 |
| Flatten > stretch > denoise | 15.01 | 8.68 | 10.78 | 9.91 | 11.09 | 0.635 |
| **Stretch > denoise > flatten** | **19.47** | **22.82** | **15.79** | 18.56 | **19.16** | **0.684** |
| Stretch > flatten > denoise | 14.81 | 8.68 | 11.03 | 9.91 | 11.11 | 0.637 |

In the same order, Gaussian 3x3 averages 16.82 dB and Gaussian 5x5 18.30 dB. Gaussian
5x5 is better on both Gaussian-noise cases, but much worse on salt-and-pepper.

**Findings**

1. **Denoise before flattening.** Flattening estimates the paper from the brightest
   pixel in each window. With salt noise that pixel is a white dot, so the shadow is not
   seen and stays: 8.68 dB, against 20.91 to 22.82 dB when denoising comes first.
2. **Stretch > denoise > flatten is best on average.** It has the highest PSNR on all 15
   pages in both Gaussian-noise cases and on 13 of 15 with shadow and salt-and-pepper.
3. **It is not best everywhere.** With low contrast and salt-and-pepper it loses about
   2.4 dB. The noise already contains 0 and 255, so stretching first changes nothing.
4. **The pipeline has a cost.** The median filter damages thin strokes. A clean page
   drops to 22.64 dB and a blurred page gets worse (20.70 to 16.86 dB). Pages with
   Gaussian noise only also lose PSNR (24.61 to 21.79 dB) although SSIM rises.
5. **Real pages (visual check only):** paper becomes white and soft shadows almost
   disappear. The black band and the blur on bad_01 remain.

**Proposed pipeline:** stretch 1-99%, median 3x3, flatten with window 25 and cutoff 0.01.
Ihab and Amr still have to agree on it before it is frozen for experiment 5.

## Experiment 3: frequency versus spatial smoothing (2026-12-18, Amr)

**Setup.** The Gaussian-noise (sigma 20) and salt-and-pepper (5%) copies of the 15
clean development pages; `data/test` was not used. FFT low-pass: ideal, Gaussian and
Butterworth (order 2) at cutoffs 0.05, 0.1, 0.2 and 0.3 cycles per pixel. Spatial
Gaussian: sigma = 1 / (2 pi cutoff), kernel = smallest odd size of at least
6 sigma + 1. Spatial mean: odd box of at least 3 with a similar spread,
sqrt(12 sigma^2 + 1). All mirror the borders ("reflect"). Metrics are against the
clean page, mean ± standard deviation over pages; time is the median of 5 runs, on
one computer. Overshoot and ripple width are measured once per filter on a synthetic
50-to-200 step edge, without rounding or clipping (ripple: within 200 pixels, more
than 1% of the step). Reproduce with `python -m experiments.exp3_smoothing`.

**Figures and data** (in `outputs/exp3/`): `quality_vs_cutoff.png`, `runtime.png`,
`spectrum.png`, `ringing_step.png`, `ringing_text.png`, `per_image.csv`,
`summary.csv`, `ringing.csv`.

| Noise | Filter | Cutoff | Kernel | PSNR (dB) | SSIM | Edge | Time (ms) | Overshoot (%) | Ripple (px) |
|---|---|---|---|---|---|---|---|---|---|
| gaussian | no filter | - | - | 24.61 ± 0.19 | 0.498 ± 0.06 | 0.966 ± 0.025 | - | - | - |
| gaussian | ideal | 0.05 | - | 17.65 ± 2.14 | 0.658 ± 0.098 | 0.241 ± 0.043 | 169.1 ± 40.0 | 8.88 | 194 |
| gaussian | gaussian | 0.05 | - | 18.35 ± 2.03 | 0.732 ± 0.077 | 0.479 ± 0.036 | 175.5 ± 37.1 | 0.0 | 0 |
| gaussian | butterworth | 0.05 | - | 18.07 ± 2.07 | 0.712 ± 0.083 | 0.41 ± 0.031 | 184.3 ± 35.9 | 3.36 | 10 |
| gaussian | spatial gaussian | 0.05 | 21 | 18.35 ± 2.03 | 0.732 ± 0.077 | 0.479 ± 0.036 | 1012.0 ± 120.0 | 0.0 | 0 |
| gaussian | spatial mean | 0.05 | 11 | 17.88 ± 2.06 | 0.689 ± 0.088 | 0.314 ± 0.063 | 284.7 ± 35.3 | 0.0 | 0 |
| gaussian | ideal | 0.1 | - | 19.0 ± 1.98 | 0.691 ± 0.073 | 0.509 ± 0.047 | 166.4 ± 33.6 | 8.62 | 48 |
| gaussian | gaussian | 0.1 | - | 19.96 ± 1.9 | 0.804 ± 0.047 | 0.717 ± 0.025 | 173.6 ± 32.6 | 0.0 | 0 |
| gaussian | butterworth | 0.1 | - | 19.54 ± 1.93 | 0.783 ± 0.056 | 0.643 ± 0.027 | 188.7 ± 38.4 | 3.37 | 5 |
| gaussian | spatial gaussian | 0.1 | 11 | 19.96 ± 1.9 | 0.804 ± 0.047 | 0.717 ± 0.025 | 281.4 ± 40.1 | 0.0 | 0 |
| gaussian | spatial mean | 0.1 | 5 | 19.3 ± 1.96 | 0.763 ± 0.055 | 0.549 ± 0.071 | 61.9 ± 6.2 | 0.0 | 0 |
| gaussian | ideal | 0.2 | - | 20.98 ± 1.8 | 0.705 ± 0.028 | 0.763 ± 0.032 | 166.4 ± 32.0 | 9.63 | 22 |
| gaussian | gaussian | 0.2 | - | 23.01 ± 1.47 | 0.805 ± 0.012 | 0.922 ± 0.015 | 175.7 ± 31.8 | 0.09 | 0 |
| gaussian | butterworth | 0.2 | - | 22.11 ± 1.65 | 0.815 ± 0.017 | 0.862 ± 0.017 | 189.7 ± 35.8 | 3.5 | 2 |
| gaussian | spatial gaussian | 0.2 | 7 | 23.05 ± 1.47 | 0.805 ± 0.012 | 0.923 ± 0.014 | 118.5 ± 11.9 | 0.0 | 0 |
| gaussian | spatial mean | 0.2 | 3 | 21.49 ± 1.6 | 0.787 ± 0.02 | 0.848 ± 0.03 | 26.9 ± 3.2 | 0.0 | 0 |
| gaussian | ideal | 0.3 | - | 23.23 ± 1.33 | 0.683 ± 0.018 | 0.919 ± 0.023 | 162.7 ± 34.8 | 10.27 | 18 |
| gaussian | gaussian | 0.3 | - | 25.09 ± 0.9 | 0.722 ± 0.029 | 0.963 ± 0.018 | 173.7 ± 34.8 | 1.13 | 1 |
| gaussian | butterworth | 0.3 | - | 24.45 ± 1.12 | 0.754 ± 0.022 | 0.947 ± 0.016 | 185.6 ± 36.0 | 4.15 | 2 |
| gaussian | spatial gaussian | 0.3 | 5 | 25.49 ± 0.7 | 0.683 ± 0.036 | 0.967 ± 0.018 | 63.2 ± 6.3 | 0.0 | 0 |
| gaussian | spatial mean | 0.3 | 3 | 21.49 ± 1.6 | 0.787 ± 0.02 | 0.848 ± 0.03 | 27.3 ± 2.6 | 0.0 | 0 |
| saltpepper | no filter | - | - | 16.26 ± 0.09 | 0.395 ± 0.053 | 0.661 ± 0.109 | - | - | - |
| saltpepper | ideal | 0.05 | - | 17.66 ± 2.14 | 0.652 ± 0.095 | 0.239 ± 0.042 | 166.0 ± 35.7 | 8.88 | 194 |
| saltpepper | gaussian | 0.05 | - | 18.36 ± 2.03 | 0.712 ± 0.074 | 0.454 ± 0.041 | 176.9 ± 36.4 | 0.0 | 0 |
| saltpepper | butterworth | 0.05 | - | 18.09 ± 2.07 | 0.702 ± 0.082 | 0.389 ± 0.034 | 188.1 ± 38.5 | 3.36 | 10 |
| saltpepper | spatial gaussian | 0.05 | 21 | 18.37 ± 2.03 | 0.712 ± 0.074 | 0.454 ± 0.041 | 999.8 ± 118.4 | 0.0 | 0 |
| saltpepper | spatial mean | 0.05 | 11 | 17.89 ± 2.05 | 0.657 ± 0.082 | 0.282 ± 0.066 | 269.5 ± 19.3 | 0.0 | 0 |
| saltpepper | ideal | 0.1 | - | 18.85 ± 1.86 | 0.63 ± 0.053 | 0.49 ± 0.055 | 164.8 ± 35.3 | 8.62 | 48 |
| saltpepper | gaussian | 0.1 | - | 19.75 ± 1.77 | 0.665 ± 0.028 | 0.648 ± 0.055 | 173.0 ± 34.0 | 0.0 | 0 |
| saltpepper | butterworth | 0.1 | - | 19.4 ± 1.85 | 0.689 ± 0.041 | 0.598 ± 0.044 | 187.3 ± 37.7 | 3.37 | 5 |
| saltpepper | spatial gaussian | 0.1 | 11 | 19.75 ± 1.77 | 0.665 ± 0.028 | 0.648 ± 0.055 | 277.1 ± 20.7 | 0.0 | 0 |
| saltpepper | spatial mean | 0.1 | 5 | 19.06 ± 1.8 | 0.584 ± 0.031 | 0.48 ± 0.087 | 63.2 ± 6.0 | 0.0 | 0 |
| saltpepper | ideal | 0.2 | - | 19.91 ± 1.28 | 0.505 ± 0.018 | 0.677 ± 0.072 | 166.2 ± 37.7 | 9.63 | 22 |
| saltpepper | gaussian | 0.2 | - | 21.22 ± 0.91 | 0.546 ± 0.029 | 0.733 ± 0.096 | 183.3 ± 46.4 | 0.09 | 0 |
| saltpepper | butterworth | 0.2 | - | 20.9 ± 1.17 | 0.563 ± 0.021 | 0.724 ± 0.082 | 192.9 ± 51.1 | 3.5 | 2 |
| saltpepper | spatial gaussian | 0.2 | 7 | 21.24 ± 0.9 | 0.546 ± 0.029 | 0.734 ± 0.096 | 117.4 ± 12.5 | 0.0 | 0 |
| saltpepper | spatial mean | 0.2 | 3 | 20.31 ± 1.14 | 0.522 ± 0.023 | 0.692 ± 0.093 | 27.1 ± 3.5 | 0.0 | 0 |
| saltpepper | ideal | 0.3 | - | 20.08 ± 0.55 | 0.452 ± 0.043 | 0.744 ± 0.103 | 165.3 ± 39.1 | 10.27 | 18 |
| saltpepper | gaussian | 0.3 | - | 20.65 ± 0.28 | 0.495 ± 0.045 | 0.72 ± 0.107 | 174.1 ± 38.0 | 1.13 | 1 |
| saltpepper | butterworth | 0.3 | - | 20.96 ± 0.45 | 0.508 ± 0.042 | 0.733 ± 0.104 | 183.7 ± 36.3 | 4.15 | 2 |
| saltpepper | spatial gaussian | 0.3 | 5 | 20.07 ± 0.17 | 0.478 ± 0.047 | 0.708 ± 0.107 | 64.7 ± 7.1 | 0.0 | 0 |
| saltpepper | spatial mean | 0.3 | 3 | 20.31 ± 1.14 | 0.522 ± 0.023 | 0.692 ± 0.093 | 28.0 ± 5.7 | 0.0 | 0 |

**Findings**

1. **Artifacts.** The ideal filter overshoots the step by 8.6-10.3% and rings for
   many pixels; around the text it leaves ghost outlines. Butterworth overshoots
   3.4-4.2%, and the spatial filters not at all. The mean filter has no overshoot but
   leaves blocky bands, and its spectrum shows the grid of zeros of a box filter.
2. **Lost detail.** At 0.05 the text is unreadable with every filter. For the Gaussian
   filters the edge score rises with the cutoff on Gaussian noise (0.479 to 0.967),
   but on salt-and-pepper it peaks at 0.2 (0.73), where less noise passes than at
   0.3. At 0.1, ideal (0.509) keeps less than Gaussian (0.717) on Gaussian noise.
3. **Little gain from smoothing this noise.** On Gaussian noise only cutoff 0.3 beats
   the unfiltered PSNR (spatial Gaussian 25.49 dB, FFT Gaussian 25.09, unfiltered
   24.61). On salt-and-pepper the best mean here is 21.24 dB (spatial Gaussian, 0.2),
   below the median 3x3 of experiment 2 (23.07 dB).
4. **Metrics can mislead.** On salt-and-pepper, mean SSIM is highest at 0.05, where
   the text cannot be read, probably because smooth paper dominates the page. Judge
   these pages by the edge score and the crops too.
5. **Run time.** FFT time does not depend on the cutoff (about 165-190 ms). Our
   spatial Gaussian grows with kernel area, from 63 ms (5x5) to about 1000 ms
   (21x21): faster than FFT up to 7x7, slower from 11x11.

**Limitations**

- The two Gaussians agree closely at cutoffs 0.05 and 0.1 (largest difference below
  0.2 grey levels on white noise) but not at 0.2 (about 3) or 0.3 (about 26). There
  sigma is under 1 pixel: the FFT filter is still cut off at 0.5 cycles per pixel
  while the sampled kernel behaves differently. A longer kernel does not help.
- The same cutoff number is not the same strength for every shape: at the cutoff the
  response is 1 (ideal), 0.61 (Gaussian) and 0.5 (Butterworth).
- The mean filter is only roughly matched, and is 3x3 at both 0.2 and 0.3.
- Spatial times are for a non-separable NumPy loop; a separable or OpenCV filter
  would be much faster. FFT times include 64 pixels of mirrored padding.
- The FFT repeats the padded image, so long ripples of the ideal filter can wrap
  around. Its ripple width at 0.05 (194) is close to the 200-pixel measuring window.
- Rounding to 0-255 clips overshoot on white paper, which hides some ringing and
  affects the ideal filter's scores.
- Synthetic noise at one strength, on 15 pages from one source.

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
