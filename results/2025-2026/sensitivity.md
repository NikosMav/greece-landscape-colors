# Does the 2025–2026 difference survive other ways of measuring it?

> **In short:** yes. Changing which image represents each season, matching the dates between years, removing water points, or changing how places are grouped for the uncertainty range moves the numbers a little. In every version, summer brightening is smaller in 2026 than in 2025. [Glossary](../../docs/glossary.md)

The primary estimate uses one point per 30 km grid cell and a real observation nearest the median RGB triplet for each season. With exactly two dates, both observations are mathematically equidistant from the median. Selecting one can make the estimate sensitive to ordering or rounding. Clear observations can also fall in different parts of the season in different years.

We recomputed the estimates from the archived observations using the component-wise median and then using only time bins with usable observations in both years. Each season has four roughly fortnightly bins. The matched analysis requires at least two common bins per season. It controls broad timing while allowing differences in the exact acquisition day.

| National red-band check | Paired sites | Share of total sample weight | Summer minus spring 2025 (pp) | Summer minus spring 2026 (pp) |
| --- | ---: | ---: | ---: | ---: |
| Published method | 335 | 96.77% | +2.51 | +1.63 |
| Remove points labelled permanent water in WorldCover 2021 | 333 | 96.75% | +2.51 | +1.63 |
| Band medians, all available bins | 335 | 96.77% | +2.55 | +1.76 |
| Band medians, all available bins at the 320 retained sites | 320 | 90.28% | +2.60 | +1.73 |
| Band medians, common bins at the same 320 sites | 320 | 90.28% | +2.56 | +1.69 |

## Does the two-date tie change the result?

With exactly two usable dates, the nearest-to-median rule has no unique answer. This affected 45 of the 1,340 site-seasons at the 335 retained sites (32 in 2025 and 13 in 2026). The published samples resolved those ties by floating-point rounding, which picked the earlier date 27 times and the later date 21 times across all paired sites. Sampling code now resolves ties to the earliest observation. The archived samples are unchanged, so we recomputed the estimates under three fixed rules.

| Two-date rule | Summer minus spring 2025 (pp) | Summer minus spring 2026 (pp) | 2026 minus 2025 contrast (pp) | 95% block interval, 60 km |
| --- | ---: | ---: | ---: | ---: |
| Published samples | +2.51 | +1.63 | −0.89 | [−1.71, −0.17] |
| Earlier date | +2.53 | +1.62 | −0.91 | [−1.77, −0.17] |
| Later date | +2.59 | +1.86 | −0.73 | [−1.38, −0.11] |
| Mean of both dates | +2.56 | +1.74 | −0.82 | [−1.50, −0.19] |

The 2026 seasonal increase ranges from 1.62 to 1.86 points depending on the rule, so its second decimal should not be read as precise. Under every rule the 2026 seasonal increase stays smaller than the 2025 increase and the interval for the contrast excludes zero.

## Other checks

At the same 320 sites, matching the timing changes each annual estimate by about 0.04 percentage points. For the published method, changing the bootstrap block width from 30 to 60 to 90 km gave exploratory intervals of [−1.74, −0.16], [−1.71, −0.17] and [−1.74, −0.13] pp for the 2026-minus-2025 red-band contrast. These checks use the same observations. Persistent cloud, the choice of one candidate scene in each bin, and residual atmospheric or terrain effects could bias every row.

## What the sample supports

The 96.77% figure is the sum of grid-cell area weights assigned to retained points divided by the sum for all 356 sampled points. Each point measures a 10 m pixel on each acquisition. A cell can include many landscapes and islands. The design supports a weighted national estimate of the clear-sky seasonal change. It provides sparse evidence about individual islands, rare land-cover classes and within-cell variation. The common sample has six bare or sparsely vegetated points and one wetland point. WorldCover labels are from 2021. Two seasonal contrasts also leave longer-term recurrence open.

A rise in red-band reflectance gives no unique change in perceived hue. The three separate band distributions in the atlas do not preserve which red, green and blue values occurred together. The paired-site data retain those triplets. Any eventual visual palette illustration needs joint measurements and an explicit choice of weighting by area, specimen, and season. No color match or mismatch of a garment follows from the national change.

## Reproduce

From the repository root, using the published data and the standard project dependencies:

```bash
python seasonal_sensitivity.py results/2025 results/2026 runs/sensitivity.json
```

[All band estimates and intervals](sensitivity.json) · [Two-year results](README.md)
