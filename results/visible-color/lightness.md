# How much does the national average hide?

> **In short:** a lot. On a lightness scale from 0 (black) to 100 (white), the middle 80% of places range from 23 to 43. The conversion gives an impossible color for 30 of 1,340 measurements, mostly under trees. Removing them barely moves the average. [Glossary](../../docs/glossary.md)

Across 335 locations observed in four seasonal windows, the middle 80% of weighted site-season estimates span **22.63 to 42.82** on the daylight lightness scale (CIELAB L*). The weighted median is **30.62**. The previously reported **33.40** is the lightness of the pooled reflectance. Calculating lightness for each observation first and then averaging gives **31.94**. The two averages differ because the conversion from relative luminance to L* is nonlinear.

![Cumulative distribution of modeled landscape lightness with the middle 80 percent shaded and the lightness of pooled reflectance marked](lightness.png)

Each matched site contributes one selected red/green/blue triplet per seasonal window. Each triplet receives one quarter of its site's grid-cell land-area weight. The analysis uses the same published white-normalized Sovdat matrix and D65 reference as the [national comparison](national-mean.md). Quantiles are the smallest observed values whose cumulative weight reaches the stated percentile. The 10th–90th percentile range measures the spread of modeled observations. An uncertainty interval for the national mean would answer a different question.

## Does the conversion behave sensibly for every triplet?

The matrix produced a negative Z coordinate for **30 of 1,340 triplets** from **25 sites**, together carrying **1.78%** of total sample weight. Physical tristimulus values for reflecting surfaces under daylight are nonnegative. Two of these triplets already had a negative input band. All modeled Y values were positive, so lightness, which depends on Y, was still defined. These failures limit interpretation of individual estimated colors even when the pooled result looks plausible.

| Treatment | Site-seasons | L* of pooled reflectance | a* | b* | Weighted median L* |
| --- | ---: | ---: | ---: | ---: | ---: |
| Published sample | 1,340 | 33.40 | −0.76 | 16.29 | 30.62 |
| Exclude negative inputs or XYZ | 1,310 | 33.55 | −0.68 | 16.10 | 30.73 |

The second row removes flagged triplets and renormalizes the remaining observation weights. A site with a removed window has a smaller total contribution in that row. The largest change in the three pooled coordinates is 0.19. This sensitivity check neither corrects the observations nor establishes accuracy on the ground. All four windows fall in April–May or July–August of 2025 and 2026.

## Is there an independent Greek field reference?

One candidate is the February 2026 agricultural UAV survey in Central Macedonia. Its corrected orthomaps include a 660 nm red band, but their other five bands are centered at 730 nm or longer. The authors identify the separate RGB orthomaps as visual references. This release therefore cannot supply an independent calibrated red/green/blue triplet for the present comparison. It also falls outside the atlas's seasonal windows. We reviewed the dataset metadata and did not treat it as a field validation result. [Dataset and band descriptions](https://doi.org/10.5281/zenodo.20594065)

## Reproduce

From the repository root, install the color-analysis dependencies and run the audit using the bundled Parquet samples and benchmark matrix.

```bash
python -m pip install -r requirements-color.txt
python landscape_lightness.py
```

The command writes the figure and summary to `runs/landscape-lightness/`. [Published numerical results](lightness.json) · [Soil conversion benchmark](soil-transfer.md) · [CIE definition of L*](https://cie.co.at/eilvterm/17-23-076)
